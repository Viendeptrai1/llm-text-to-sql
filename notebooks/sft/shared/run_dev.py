"""Resume base + tune-selected BF16 dev inference, with explicit account fallback.

No training or checkpoint selection on dev. Generation is durable per ID; SQLite
scoring starts only after GPU shutdown and is serialized across both controllers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import zipfile
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from dotenv import load_dotenv  # noqa: E402

from notebooks.sft.shared.notebook_workflow import (  # noqa: E402
    UV,
    command_environment,
    settings,
    verify_inference_endpoint,
)
from scripts.select_sft_checkpoint import run_dir, served_name, tag  # noqa: E402
from vitext2sql.column_descriptions import load_column_descriptions  # noqa: E402
from vitext2sql.data import select_examples  # noqa: E402
from vitext2sql.evaluate import evaluate_file  # noqa: E402
from vitext2sql.llm import LLM, load_model_config  # noqa: E402
from vitext2sql.methods import zero_shot  # noqa: E402
from vitext2sql.prompts import SYSTEM  # noqa: E402
from vitext2sql.run import _description_digest, _git  # noqa: E402


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def sha256(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def read_predictions(path, expected_ids):
    rows = (
        [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if path.exists()
        else []
    )
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids) or not set(ids) <= expected_ids:
        raise ValueError("Prediction IDs are duplicated or belong to another dataset")
    return set(ids)


def bind_run(path, expected, *, scoring_override=False):
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if scoring_override and old and expected.get("method") == old.get("method") == "zero_shot":
        # SQL scoring is independent of zero-shot generation. Preserve the
        # historical generation record; metrics/audit state the effective policy.
        expected = {**expected, "sql_timeout_s": old.get("sql_timeout_s")}
    if old and any(old.get(key) != value for key, value in expected.items()):
        raise ValueError("Refusing to resume with changed data, prompt, weights, or decoding")
    value = {**old, **expected}
    value.setdefault("invocations", [])
    return value


def can_fallback(error):
    """Never migrate a data/provenance/authentication error to another account."""
    if isinstance(error, ValueError):
        return False
    status = error.code if isinstance(error, HTTPError) else getattr(error, "status_code", None)
    if status is not None:
        return status in {402, 408, 429, 500, 502, 503, 504}
    if error.__cause__ is not None:
        return can_fallback(error.__cause__)
    return isinstance(error, (RuntimeError, ConnectionError, TimeoutError)) or type(
        error
    ).__name__ in {"APIConnectionError", "APITimeoutError"}


@contextmanager
def scoring_lock():
    """OS releases this local lock even if a controller crashes."""
    path = ROOT / "outputs/training/notebook_sessions/dev_scoring.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        while True:
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (OSError, BlockingIOError):
                time.sleep(2)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class Controller:
    def __init__(self, model, fallback):
        self.model, self.fallback = model, fallback
        self.folder = ROOT / "outputs/training/notebook_sessions" / model
        self.session = json.loads((self.folder / "session.json").read_text(encoding="utf-8"))
        selection = json.loads((self.folder / "selection.json").read_text(encoding="utf-8"))
        if selection["run_id"] != self.session["run_id"] or selection["model"] != model:
            raise ValueError("Tune selection does not belong to the current run")
        self.step, self.run_id = selection["selected_step"], selection["run_id"]
        self.base = load_model_config(model)
        self.audit = json.loads((self.folder / "dev_prompt_audit.json").read_text(encoding="utf-8"))
        if self.audit["model"]["revision"] != self.base["revision"] or self.audit["n"] != 1534:
            raise ValueError("Run CPU dev prompt audit for the pinned model first")
        if self.audit["max_prompt_tokens"] + 1024 > 16384 or self.audit["min_prompt_tokens"] < 50:
            raise ValueError("Invalid prompt audit or context budget")
        if sha256(ROOT / "data/vibird/vibird_dev.json") != self.audit["dev_sha256"]:
            raise ValueError("Dev changed after prompt audit")
        self.metadata = ROOT / "data/processed/vibird_sft_vi/metadata.jsonl"
        if sha256(self.metadata) != self.audit["descriptions_sha256"]:
            raise ValueError("Descriptions changed after prompt audit")
        for relative, expected_hash in self.audit["sqlite_sha256"].items():
            if sha256(ROOT / relative) != expected_hash:
                raise ValueError("Dev SQLite changed after prompt audit")
        self.examples = select_examples({"dataset": "vibird", "split": "dev", "lang": "vi"})
        self.ids = {ex.id for ex in self.examples}
        if len(self.examples) != len(self.ids) or len(self.ids) != 1534:
            raise ValueError("Expected all 1534 unique dev records")
        self.descriptions = load_column_descriptions(self.metadata)
        self.adapter = self.session["adapters"][str(self.step)]
        self.adapter_dir = self.folder / self.run_id / f"checkpoint-{self.step}"
        for name, key in (
            ("adapter_model.safetensors", "adapter_sha256"),
            ("adapter_config.json", "adapter_config_sha256"),
        ):
            if sha256(self.adapter_dir / name) != self.adapter[key]:
                raise ValueError("Selected adapter changed after tune selection")
        self.primary = settings(ROOT, model)["profile"]
        self.app = f"vits-{model}-dev"
        self.log = self.folder / "dev_orchestration.log"
        self.active = None
        load_dotenv(ROOT / ".env")
        self.key = os.environ.get("LLM_API_KEY")
        if not self.key:
            raise ValueError("Missing inference API key")

    def mark(self, stage, **fields):
        value = {
            "stage": stage,
            "utc": datetime.now(UTC).isoformat(),
            "model": self.model,
            "run_id": self.run_id,
            "selected_step": self.step,
            **fields,
        }
        write_json(self.folder / "dev_status.json", value)
        with self.log.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(value) + "\n")
        print(json.dumps(value), flush=True)

    def env(self, profile, **extra):
        return command_environment(
            ROOT,
            {
                "VITS_SFT_MODEL": self.model,
                "MODAL_PROFILE": profile,
                "MODAL_ENVIRONMENT": "main",
                "PYTHONUTF8": "1",
                "PYTHONUNBUFFERED": "1",
                **extra,
            },
        )

    def command(self, args, profile, **extra):
        with self.log.open("a", encoding="utf-8") as stream:
            result = subprocess.run(
                [str(a) for a in args],
                cwd=ROOT,
                env=self.env(profile, **extra),
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
        if result.returncode:
            raise RuntimeError("Modal command failed; see dev_orchestration.log")

    def verify_account(self, profile):
        result = subprocess.run(
            [*UV, "modal", "profile", "list", "--json"],
            cwd=ROOT,
            env=self.env(profile),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        if not any(
            row["name"] == profile and row["workspace"] == profile
            for row in json.loads(result.stdout)
        ):
            raise ValueError("Profile points to a different workspace")

    def transfer_cache(self, profile):
        """Fallback only: copy the pinned Gemma snapshot without HF credentials or GPU."""
        if self.model != "gemma-4-e4b" or profile == self.primary:
            return
        self.mark("copy_fallback_cache", profile=profile)
        cache_root = self.folder / "fallback_cache"
        cache_root.mkdir(exist_ok=True)
        remote = f"/hub/models--google--gemma-4-E4B-it/snapshots/{self.base['revision']}"
        self.command(
            [
                *UV,
                "modal",
                "volume",
                "get",
                "vits-sft-hf-cache",
                remote,
                cache_root,
                "--force",
                "--profile",
                self.primary,
                "--env",
                "main",
            ],
            self.primary,
        )
        matches = list(cache_root.rglob("config.json"))
        if len(matches) != 1 or not list(matches[0].parent.glob("*.safetensors")):
            raise ValueError("Fallback snapshot lacks the pinned base weights")
        self.command(
            [
                *UV,
                "modal",
                "volume",
                "put",
                "vits-sft-hf-cache",
                matches[0].parent,
                remote,
                "--force",
                "--profile",
                profile,
                "--env",
                "main",
            ],
            profile,
        )

    def deploy(self, profile):
        self.verify_account(profile)
        self.transfer_cache(profile)
        self.command(
            [
                *UV,
                "python",
                "-c",
                "import os,modal; "
                "modal.Volume.objects.create('vits-adapters',version=2,"
                "allow_existing=True,environment_name='main'); "
                "modal.Secret.objects.create('vits-vllm',"
                "{'VLLM_API_KEY':os.environ['VLLM_API_KEY']},"
                "allow_existing=True,environment_name='main')",
            ],
            profile,
            VLLM_API_KEY=self.key,
        )
        if profile != self.primary:
            self.command(
                [
                    *UV,
                    "modal",
                    "volume",
                    "put",
                    "vits-adapters",
                    self.adapter_dir,
                    self.adapter["remote_path"],
                    "--force",
                    "--profile",
                    profile,
                    "--env",
                    "main",
                ],
                profile,
            )
        self.mark("deploy_dev", profile=profile)
        self.command(
            [
                *UV,
                "modal",
                "deploy",
                "notebooks/sft/modal_apps/serve_inference.py",
                "--profile",
                profile,
                "--env",
                "main",
            ],
            profile,
            MODEL=self.model,
            GPU="L40S",
            SFT_COMPARISON="1",
            APP_SUFFIX="dev",
            LORA=f"{served_name(self.model, self.step)}={self.adapter['remote_path']}",
        )
        self.active = profile
        from scripts.modal_train_job import _client

        modal = _client({"profile": profile, "environment": "main"})
        endpoint = (
            modal.Server.from_name(self.app, "Server", environment_name="main")
            .get_url()
            .rstrip("/")
            + "/v1"
        )
        self.mark("warming_dev", profile=profile, endpoint=endpoint)
        cards = verify_inference_endpoint(
            endpoint, self.model, self.base["hf_id"], {str(self.step): self.adapter}, self.key
        )
        return endpoint, cards

    def stop(self):
        if self.active:
            profile = self.active
            self.command(
                [
                    *UV,
                    "modal",
                    "app",
                    "stop",
                    self.app,
                    "--yes",
                    "--profile",
                    profile,
                    "--env",
                    "main",
                ],
                profile,
            )
            self.active = None
            self.mark("gpu_stopped", profile=profile)
            try:
                self.command(
                    [
                        *UV,
                        "modal",
                        "volume",
                        "get",
                        "vits-adapters",
                        f"/.runtime/{self.app}.json",
                        self.folder / f"dev_runtime_{profile}.json",
                        "--force",
                        "--profile",
                        profile,
                        "--env",
                        "main",
                    ],
                    profile,
                )
            except RuntimeError:
                self.mark("runtime_metadata_unavailable", profile=profile)

    def experiment(self, step):
        return {
            "dataset": "vibird",
            "split": "dev",
            "subset": None,
            "lang": "vi",
            "model": self.model,
            "method": "zero_shot",
            "sample_rows": 0,
            "limit": None,
            "shard": None,
            "shuffle": None,
            "sql_timeout_s": None,
            "tag": tag(self.run_id, step),
            "served_model": served_name(self.model, step),
            "column_descriptions": str(self.metadata),
            "column_descriptions_prompt_sha256": _description_digest(self.descriptions),
            "prompt_contract_sha256": hashlib.sha256(
                (SYSTEM + "\ncolumn-descriptions-v5").encode()
            ).hexdigest(),
            "dev_prompt_sha256": self.audit["prompt_sha256"],
            "dev_sha256": self.audit["dev_sha256"],
            "hf_id": self.base["hf_id"],
            "revision": self.base["revision"],
            "request": self.base["request"],
            "adapter_sha256": None if step == 0 else self.adapter["adapter_sha256"],
        }

    def completed_predictions(self):
        for step in (0, self.step):
            directory = run_dir(self.model, self.run_id, step, "dev")
            config_path = directory / "run_config.json"
            if not config_path.exists():
                return False
            bind_run(config_path, self.experiment(step), scoring_override=True)
            if read_predictions(directory / "predictions.jsonl", self.ids) != self.ids:
                return False
        return True

    def generate(self, step, endpoint, cards, profile):
        directory = run_dir(self.model, self.run_id, step, "dev")
        directory.mkdir(parents=True, exist_ok=True)
        expected = self.experiment(step)
        config_path, pred_path = directory / "run_config.json", directory / "predictions.jsonl"
        if pred_path.exists() and not config_path.exists():
            raise ValueError("Predictions have no provenance; refusing resume")
        config = bind_run(config_path, expected, scoring_override=True)
        done = read_predictions(pred_path, self.ids)
        todo = iter(ex for ex in self.examples if ex.id not in done)
        invocation = {
            "profile": profile,
            "endpoint": endpoint,
            "utc": datetime.now(UTC).isoformat(),
            "git_commit": _git("rev-parse", "HEAD"),
            "endpoint_models": cards,
            "generated_before": len(done),
            "max_retries": 1,
            "http_timeout_s": 60,
        }
        config["invocations"].append(invocation)
        write_json(config_path, config)
        self.mark("generate_dev", profile=profile, step=step, generated=len(done), n=1534)
        llm = LLM(self.model, endpoint, api_key=self.key, served_name=expected["served_model"])
        llm.client = llm.client.with_options(max_retries=1, timeout=60)
        cfg = SimpleNamespace(sample_rows=0, descriptions=self.descriptions)
        pool, pending = ThreadPoolExecutor(16), {}
        failure = None
        try:
            with pred_path.open("a", encoding="utf-8") as stream:

                def submit():
                    ex = next(todo, None)
                    if ex is not None:
                        pending[pool.submit(zero_shot, replace(ex, gold_sql=""), llm, cfg)] = ex

                for _ in range(16):
                    submit()
                while pending:
                    ready, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for future in ready:
                        ex = pending.pop(future)
                        try:
                            value = future.result()
                        except Exception as error:
                            failure = error
                            continue
                        stream.write(
                            json.dumps(
                                {
                                    "id": ex.id,
                                    "db_id": ex.db_id,
                                    **value,
                                    "inference_profile": profile,
                                },
                                ensure_ascii=False,
                            )
                            + "\n"
                        )
                        stream.flush()
                        os.fsync(stream.fileno())
                        done.add(ex.id)
                    if failure:
                        invocation["error_type"] = type(failure).__name__
                        invocation["http_status"] = getattr(failure, "status_code", None)
                        raise RuntimeError(
                            "Inference interrupted; completed predictions preserved"
                        ) from failure
                    for _ in ready:
                        submit()
                    if len(done) % 25 < len(ready) or len(done) == 1534:
                        self.mark(
                            "generate_dev", profile=profile, step=step, generated=len(done), n=1534
                        )
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
            invocation["generated_after"] = len(done)
            write_json(config_path, config)
        if len(done) != 1534:
            raise ValueError("Incomplete dev predictions")

    def run(self):
        profiles = list(dict.fromkeys([self.primary, *([self.fallback] if self.fallback else [])]))
        if self.completed_predictions():
            profiles = []  # Scoring-only resume must not allocate another GPU.
        for index, profile in enumerate(profiles):
            try:
                endpoint, cards = self.deploy(profile)
                for step in (0, self.step):
                    self.generate(step, endpoint, cards, profile)
                break
            except Exception as error:
                self.mark("inference_interrupted", profile=profile, error_type=type(error).__name__)
                if index == len(profiles) - 1 or not can_fallback(error):
                    raise
                self.mark("switch_account", source=profile, destination=profiles[index + 1])
            finally:
                self.stop()
        self.mark("waiting_cpu_scoring")
        with scoring_lock():
            metrics = {}
            for step in (0, self.step):
                directory = run_dir(self.model, self.run_id, step, "dev")
                self.mark("score_dev_cpu", step=step, workers=1, n=1534)
                metrics[str(step)] = evaluate_file(
                    directory / "predictions.jsonl", timeout=None, workers=1
                )
                if metrics[str(step)]["n"] != 1534 or metrics[str(step)]["missing_predictions"]:
                    raise ValueError("Incomplete dev scoring")
        valid = all(not row["gold_errors"] for row in metrics.values())
        summary = {
            "model": self.model,
            "run_id": self.run_id,
            "selected_step": self.step,
            "n": 1534,
            "metrics": metrics,
            "gold_valid": valid,
            "ex_gain_points": round(metrics[str(self.step)]["ex"] - metrics["0"]["ex"], 2),
        }
        write_json(self.folder / "dev_results.json", summary)
        self.mark("completed" if valid else "completed_with_gold_errors", results=summary)
        self.backup()

    def backup(self):
        archive = self.folder / self.run_id / "dev_artifacts.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
            paths = [
                self.folder / name
                for name in ("dev_status.json", "dev_results.json", "dev_prompt_audit.json")
            ]
            paths += list(self.folder.glob("dev_runtime_*.json"))
            paths += [
                path
                for step in (0, self.step)
                for path in run_dir(self.model, self.run_id, step, "dev").rglob("*")
                if path.is_file()
            ]
            for path in paths:
                output.write(path, path.relative_to(ROOT))
        profile = self.fallback or self.primary
        self.command(
            [
                *UV,
                "modal",
                "volume",
                "put",
                "vits-sft-backups",
                archive,
                f"/{self.run_id}/evaluation/dev_artifacts.zip",
                "--force",
                "--profile",
                profile,
                "--env",
                "main",
            ],
            profile,
        )
        print(f"Dev artifacts backed up to {profile}/main, vits-sft-backups.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("gemma-4-e4b", "qwen2.5-coder-7b"))
    parser.add_argument("--fallback-profile", choices=("huynghiem",))
    args = parser.parse_args()
    controller = Controller(args.model, args.fallback_profile)
    try:
        controller.run()
    except Exception as error:
        controller.mark("failed", error_type=type(error).__name__)
        raise


if __name__ == "__main__":
    main()
