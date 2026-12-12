"""Generate SQL for a dataset split with one model + one method, then score it.

    uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot --limit 50

Writes to outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/:
    run_config.json     the arguments of the run
    predictions.jsonl   one line per example (appended as they finish)
    results.jsonl       per-example correctness
    metrics.json        EX overall and by difficulty / sql_class

Re-running the same command resumes: examples already in predictions.jsonl are skipped.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from tqdm import tqdm

from .column_descriptions import ColumnDescriptionIndex, load_column_descriptions
from .data import DATASETS, ROOT, select_examples
from .diagnostics import SUSPECTS
from .evaluate import evaluate_file, print_metrics, read_jsonl
from .evaluation import TIMEOUT, parse_timeout
from .feedback import CONTENTS, TRIGGERS, FeedbackConfig
from .fewshot import SELECTIONS
from .llm import LLM, load_model_config
from .methods import METHODS, NO_LLM
from .prompts import SYSTEM


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dataset", required=True, choices=sorted(DATASETS))
    ap.add_argument("--split", default="dev")
    ap.add_argument(
        "--subset",
        help="named subset of the split from splits/<dataset>_<split>.json (e.g. tune, fit)",
    )
    ap.add_argument("--lang", default="vi", choices=("vi", "en"), help="question language (vi)")
    ap.add_argument("--method", default="zero_shot", choices=sorted(METHODS))
    ap.add_argument(
        "--model",
        help="key in notebooks/sft/configs/model_registry.yaml (not needed for --method gold)",
    )
    ap.add_argument("--base-url", help="OpenAI-compatible endpoint; default: $LLM_BASE_URL")
    ap.add_argument(
        "--served-model", help="model name on the endpoint if it differs from --model (Ollama)"
    )
    ap.add_argument("--sample-rows", type=int, default=0, help="example rows per table in prompt")
    ap.add_argument(
        "--column-descriptions",
        type=Path,
        metavar="PATH",
        help="add all available English column descriptions for each database and split "
        "from PATH (JSONL); appends '-with-descriptions' to the method folder; "
        "use a new --tag if metadata changes",
    )
    ap.add_argument("--limit", type=int, help="only the first N examples (smoke tests)")
    ap.add_argument(
        "--shard",
        type=parse_shard,
        metavar="K/N",
        help="run only examples whose position i satisfies i %% N == K (0-based), after "
        "--shuffle/--limit; use a separate --out per shard and merge predictions afterwards",
    )
    ap.add_argument(
        "--shuffle", type=int, metavar="SEED", help="shuffle with this seed before --limit"
    )
    ap.add_argument("--workers", type=int, default=16, help="concurrent requests")
    ap.add_argument(
        "--eval-workers",
        type=int,
        default=8,
        help="concurrent SQLite scoring tasks; use 1 to avoid CPU contention during SFT selection",
    )
    ap.add_argument(
        "--timeout",
        type=parse_timeout,
        default=TIMEOUT,
        metavar="SECONDS|none",
        help="positive seconds per SQL execution, or none for no time limit (default: 30)",
    )
    ap.add_argument(
        "--expect-adapter",
        metavar="SHA256|none",
        help="check the endpoint's /health before running: the served LoRA adapter must have "
        "this SHA-256 ('none' = base model without adapter); refuses to start otherwise",
    )
    ap.add_argument("--tag", help="suffix for the output folder, to keep variants apart")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs")
    fs = ap.add_argument_group("few-shot (--method few_shot, or exec_feedback started few-shot)")
    fs.add_argument("--shots", type=int, default=0, help="solved examples from the fit pool")
    fs.add_argument(
        "--shot-select",
        default="similar",
        choices=SELECTIONS,
        help="similar = closest pool questions (TF-IDF); random = seeded by question id",
    )
    fb = ap.add_argument_group("execution feedback (--method exec_feedback)")
    d = FeedbackConfig()
    fb.add_argument(
        "--fb-trigger",
        default=d.trigger,
        choices=TRIGGERS,
        help="when the model gets feedback: SQL error only / also empty or all-NULL results / "
        "always (it is shown the result and asked to check it)",
    )
    fb.add_argument(
        "--fb-value-hints",
        action=argparse.BooleanOptionalAction,
        default=d.value_hints,
        help="on an empty result, report stored values close to the query's string literals",
    )
    fb.add_argument(
        "--fb-schema-hints",
        action=argparse.BooleanOptionalAction,
        default=d.schema_hints,
        help="on an unknown or ambiguous column/table, say where the name really is",
    )
    fb.add_argument("--fb-rows", type=int, default=d.show_rows, help="result rows shown to model")
    fb.add_argument("--fb-rounds", type=int, default=d.max_rounds, help="max repair rounds")
    fb.add_argument(
        "--fb-content",
        default=d.content,
        choices=CONTENTS,
        help="control experiments: what the model learns from execution. full = the method; "
        "signal = only that something looks wrong; none = self-review (with --fb-trigger "
        "always, execution is used for nothing). signal/none send no hints and no rows",
    )
    fb.add_argument(
        "--fb-diagnostics",
        action=argparse.BooleanOptionalAction,
        default=d.diagnostics,
        help="design version 3: explain why a query failed, timed out or returned nothing "
        "(which join or filter empties it, SQLite forms of foreign functions, ...)",
    )
    fb.add_argument(
        "--fb-suspect",
        default=",".join(d.suspect),
        help="design version 3: comma-separated checks that send feedback on results that ran "
        f"but look wrong; choose from {', '.join(SUSPECTS)}",
    )
    args = ap.parse_args(argv)
    if args.method not in NO_LLM and not args.model:
        ap.error(f"--model is required for --method {args.method}")
    if args.method == "few_shot" and args.shots < 1:
        ap.error("--method few_shot needs --shots 1 or more")
    if args.method in ("zero_shot", "gold") and args.shots:
        ap.error(f"--method {args.method} takes no --shots (use few_shot)")
    if args.column_descriptions is not None and args.method in NO_LLM:
        ap.error("--column-descriptions requires a method that prompts a model")
    shots_tag = f"{args.shot_select}-k{args.shots}" if args.shots else ""
    if args.method == "few_shot":
        args.tag = args.tag or shots_tag
    if args.method == "exec_feedback":
        try:
            variant = FeedbackConfig.from_cfg(args)
        except ValueError as e:
            ap.error(str(e))
        # Each variant gets its own folder, so resuming never mixes two configurations.
        args.tag = args.tag or variant.slug() + (f"-fs-{shots_tag}" if shots_tag else "")
    return args


def output_dir(args: argparse.Namespace) -> Path:
    method_dir = args.method + (f"-{args.tag}" if args.tag else "")
    if args.column_descriptions is not None:
        method_dir += "-with-descriptions"
    split = args.split + (f".{args.subset}" if args.subset else "")
    return args.out / f"{args.dataset}-{split}-{args.lang}" / (args.model or "none") / method_dir


def _description_digest(index: ColumnDescriptionIndex) -> str:
    """Hash the normalized prompt inputs, not JSONL ordering or provenance fields."""
    digest = hashlib.sha256()
    for (split, db_id), entries in sorted(index.items()):
        for entry in entries:
            rules = [
                (rule.rule_id, rule.text, rule.source, rule.triggers)
                for rule in entry.evidence_rules
            ]
            record = (split, db_id, entry.table, entry.column, entry.text, rules)
            digest.update(json.dumps(record).encode("ascii") + b"\n")
    return digest.hexdigest()


def _git(*cmd: str) -> str | None:
    try:
        out = subprocess.run(["git", *cmd], cwd=ROOT, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def provenance(args: argparse.Namespace) -> dict:
    """What a number in the report must be traceable to: code, weights, endpoint, time."""
    info = {
        "started_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sql_timeout_s": args.timeout,
        # Runs on a copy of the repo without .git (e.g. a Colab VM) take the commit
        # from VITS_GIT_COMMIT, set from the machine that copied the code.
        "git_commit": _git("rev-parse", "HEAD") or os.environ.get("VITS_GIT_COMMIT"),
        "git_dirty": bool(_git("status", "--porcelain"))
        if _git("rev-parse", "HEAD")
        else os.environ.get("VITS_GIT_DIRTY") == "1",
    }
    if args.method not in NO_LLM:
        load_dotenv(ROOT / ".env")
        model = load_model_config(args.model)
        info |= {
            "base_url": args.base_url or os.environ.get("LLM_BASE_URL"),
            "served_model": args.served_model or args.model,
            "hf_id": model.get("hf_id"),
            "revision": model.get("revision"),
            "request": model["request"],
        }
    return info


def parse_shard(text: str) -> tuple[int, int]:
    try:
        k, n = (int(part) for part in text.split("/"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected K/N, e.g. 0/2") from exc
    if not 0 <= k < n:
        raise argparse.ArgumentTypeError("need 0 <= K < N")
    return k, n


def check_endpoint(base_url: str | None, expected_adapter: str) -> dict:
    """Read the serving endpoint's /health and require the expected adapter identity.

    Guards against pointing a run at the wrong model (base vs fine-tuned share one
    served revision and differ only in the adapter)."""
    if not base_url:
        raise SystemExit("--expect-adapter needs --base-url or LLM_BASE_URL")
    root = base_url.rstrip("/").removesuffix("/v1")
    try:
        with urllib.request.urlopen(f"{root}/health", timeout=30) as response:
            health = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot read {root}/health: {exc}") from exc
    want = None if expected_adapter.lower() == "none" else expected_adapter.lower()
    got = health.get("adapter_sha256")
    if health.get("status") != "ready" or got != want:
        raise SystemExit(
            f"Endpoint {root} serves adapter {got!r} (status {health.get('status')!r}); "
            f"expected {want!r}. Wrong port or model."
        )
    return health


def main() -> None:
    args = parse_args()
    endpoint_health = None
    if args.expect_adapter is not None:
        endpoint_health = check_endpoint(
            args.base_url or os.environ.get("LLM_BASE_URL"), args.expect_adapter
        )
    descriptions = None
    description_digest = None
    if args.column_descriptions is not None:
        try:
            args.column_descriptions = args.column_descriptions.resolve()
            descriptions = load_column_descriptions(args.column_descriptions)
        except (OSError, ValueError) as exc:
            raise SystemExit(f"Cannot load --column-descriptions: {exc}") from exc
        description_digest = _description_digest(descriptions)

    out_dir = output_dir(args)
    config_path = out_dir / "run_config.json"
    pred_path = out_dir / "predictions.jsonl"
    previous = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    if config_path.exists() or pred_path.exists():
        previous_timeout = parse_timeout(
            previous.get("sql_timeout_s", previous.get("timeout", TIMEOUT))
        )
        if previous_timeout != args.timeout:
            raise SystemExit(
                f"Cannot resume {out_dir}: SQL timeout policy differs from the previous run. "
                "Use a new --tag."
            )
    prompt_digest = (
        hashlib.sha256((SYSTEM + "\ncolumn-descriptions-v5").encode("utf-8")).hexdigest()
        if args.method not in NO_LLM
        else None
    )
    if (
        (config_path.exists() or pred_path.exists())
        and prompt_digest is not None
        and previous.get("prompt_contract_sha256") != prompt_digest
    ):
        raise SystemExit(
            f"Cannot resume {out_dir}: prompt contract is different or unrecorded. Use a new --tag."
        )
    if previous.get("invocations") and args.method not in NO_LLM:
        last = previous["invocations"][-1]
        served = args.served_model or args.model
        if ("served_model" in last and last["served_model"] != served) or (
            "endpoint_adapter_sha256" in last
            and endpoint_health is not None
            and last["endpoint_adapter_sha256"] != endpoint_health.get("adapter_sha256")
        ):
            raise SystemExit(
                f"Cannot resume {out_dir}: the served model or adapter differs from the "
                "previous run. Use a new --tag."
            )
    previous_digest = previous.get("column_descriptions_prompt_sha256")
    if (config_path.exists() or pred_path.exists()) and previous_digest != description_digest:
        raise SystemExit(
            f"Cannot resume {out_dir}: column descriptions differ from the previous run. "
            "Use a new --tag."
        )

    examples = select_examples(vars(args))
    if args.shard is not None:
        k, n = args.shard
        examples = [ex for i, ex in enumerate(examples) if i % n == k]
    out_dir.mkdir(parents=True, exist_ok=True)
    config = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    config["sql_timeout_s"] = config.pop("timeout")
    config["column_descriptions_prompt_sha256"] = description_digest
    config["prompt_contract_sha256"] = prompt_digest
    args.descriptions = descriptions
    # One entry per invocation: a resumed run may span several commits or endpoints.
    invocation = provenance(args)
    if endpoint_health is not None:
        invocation["endpoint_adapter_sha256"] = endpoint_health.get("adapter_sha256")
        invocation["endpoint_health"] = endpoint_health
    config["invocations"] = [*previous.get("invocations", []), invocation]
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    done = {p["id"] for p in read_jsonl(pred_path)} if pred_path.exists() else set()
    todo = [ex for ex in examples if ex.id not in done]
    print(f"{len(examples)} examples, {len(done)} already done, {len(todo)} to run -> {out_dir}")

    timing = {}
    if todo:
        t0 = time.monotonic()
        method = METHODS[args.method]
        llm = (
            None
            if args.method in NO_LLM
            else LLM(args.model, args.base_url, served_name=args.served_model)
        )
        failed = 0
        with (
            open(pred_path, "a", encoding="utf-8") as f,
            ThreadPoolExecutor(args.workers) as pool,
        ):
            futures = {pool.submit(method, ex, llm, args): ex for ex in todo}
            for fut in tqdm(as_completed(futures), total=len(futures), desc="predict"):
                ex = futures[fut]
                try:
                    pred = fut.result()
                except Exception as e:  # keep going; the example is retried on resume
                    failed += 1
                    tqdm.write(f"[{ex.id}] {type(e).__name__}: {e}")
                    continue
                row = {"id": ex.id, "db_id": ex.db_id, **pred}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
        if failed:
            print(f"{failed} examples failed and have no prediction; re-run to retry them.")
        timing = {
            "generated": len(todo) - failed,
            "generate_seconds": round(time.monotonic() - t0, 1),
        }

    t0 = time.monotonic()
    metrics = evaluate_file(pred_path, args.timeout, args.eval_workers)
    timing["evaluate_seconds"] = round(time.monotonic() - t0, 1)
    # Wall-clock time of this invocation, for cost and throughput estimates.
    config["invocations"][-1] |= timing
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    print_metrics(metrics)


if __name__ == "__main__":
    main()
