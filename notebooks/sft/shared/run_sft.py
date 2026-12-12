"""CMD entry point for prepare -> full train -> tune checkpoint selection."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import sys
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src"))

from dotenv import load_dotenv  # noqa: E402

from notebooks.sft.shared.notebook_workflow import (  # noqa: E402
    UV,
    evaluation_arguments,
    prepare_adapters,
    run_command,
    save_session,
    settings,
    verify_inference_endpoint,
    verify_workspace,
)
from vitext2sql.llm import load_model_config  # noqa: E402
from vitext2sql.training.config import (  # noqa: E402
    CONFIG_PATH,
    SFT_MODELS,
    STACKS,
    file_digest,
    resolve_config,
    resolve_schedule,
)
from vitext2sql.training.metadata import _lock  # noqa: E402


def committed_sources(repo):
    """Match exact Git blobs deployed by git archive, regardless of checkout line endings."""
    from scripts.sync_code import git

    files = {
        "config_sha256": "notebooks/sft/configs/shared_sft_lora_bf16.yaml",
        "models_sha256": "notebooks/sft/configs/model_registry.yaml",
        "lock_sha256": "uv.lock",
    }
    return {
        key: hashlib.sha256(git(repo, "show", f"HEAD:{path}")).hexdigest()
        for key, path in files.items()
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=tuple(SFT_MODELS))
    parser.add_argument(
        "action",
        nargs="?",
        default="preview",
        choices=("preview", "prepare", "train", "result", "serve", "select", "stop"),
    )
    parser.add_argument(
        "--reuse-snapshot",
        action="store_true",
        help="prepare: reuse the previously uploaded shared snapshot; CPU preflight verifies it",
    )
    parser.add_argument("--endpoint", help="select: URL printed by serve, ending in /v1")
    parser.add_argument(
        "--call-id", help="result: recover a submitted call ID from the Modal dashboard"
    )
    args = parser.parse_args(argv)
    os.environ["VITS_SFT_MODEL"] = args.model
    if args.reuse_snapshot and args.action != "prepare":
        parser.error("--reuse-snapshot applies to prepare")
    if args.endpoint and args.action != "select":
        parser.error("--endpoint applies to select")
    if args.call_id and args.action != "result":
        parser.error("--call-id applies to result")
    runtime = settings(REPO)
    scope = ["--profile", runtime["profile"], "--env", runtime["environment"]]
    if args.action == "stop":
        # Releasing inference resources must also work if local data/session files are missing.
        run_command(
            REPO,
            [*UV, "modal", "app", "stop", f"vits-{args.model}-sft", "--yes", *scope],
            execute=True,
            remote=True,
        )
        return
    config = resolve_config(CONFIG_PATH, root=REPO, model_key=args.model)
    request = load_model_config(args.model)["request"]
    if (
        request.get("temperature") != 0.0
        or request.get("max_tokens") != config["evaluation"]["max_new_tokens"]
        or request.get("extra_body", {}).get("repetition_penalty")
        != config["evaluation"]["repetition_penalty"]
    ):
        raise ValueError("Inference request differs from the shared greedy evaluation recipe")
    if (
        args.model == "gemma-4-e4b"
        and request.get("extra_body", {}).get("chat_template_kwargs", {}).get("enable_thinking")
        is not False
    ):
        raise ValueError("Gemma SFT evaluation requires enable_thinking=false")
    schedule = resolve_schedule(config, 8162)
    if (
        schedule["optimizer_updates_per_epoch"] != 511
        or schedule["total_optimizer_updates"] != 1022
    ):
        raise ValueError(
            "This pipeline selects checkpoints 511/1022; use the shared two-epoch recipe"
        )
    data_dir = Path(os.environ.get("VITS_DATA_DIR", REPO / "data")).resolve()
    package = data_dir / "processed/vibird_sft_vi"
    manifest = package / "manifest.json"
    snapshot = hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None
    state_path = REPO / "outputs/training/notebook_sessions" / args.model / "session.json"
    state = {"model": args.model, "run_id": "", "train_call_id": "", "endpoint": ""}
    if state_path.is_file():
        state.update(json.loads(state_path.read_text(encoding="utf-8")))
    if state["model"] != args.model:
        raise ValueError("Session belongs to a different model")
    if state.get("profile", runtime["profile"]) != runtime["profile"]:
        raise ValueError("Session belongs to a different Modal profile")
    if state.get("environment", runtime["environment"]) != runtime["environment"]:
        raise ValueError("Session belongs to a different Modal environment")
    state.update(profile=runtime["profile"], environment=runtime["environment"])
    print(
        json.dumps(
            {
                "model": config["model"],
                "profile": runtime["profile"],
                "environment": runtime["environment"],
                "snapshot": snapshot,
                "schedule": schedule,
                "lora": config["lora"],
                "training": config["training"],
                "evaluation": config["evaluation"],
                "inference_request": request,
                "session": state,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if args.action == "preview":
        return

    print(verify_workspace(REPO))
    extra = {"VITS_DATA_DIR": str(data_dir)}
    job_script = [*UV, "python", "scripts/modal_train_job.py"]

    def execute(arguments, *, environment=None, json_output=False):
        return run_command(
            REPO,
            arguments,
            execute=True,
            extra_env={**extra, **(environment or {})},
            json_output=json_output,
        )

    def persist():
        save_session(state_path, state, execute=True)

    if args.action == "prepare":
        # Refuse before uploads/deploy if the source publisher cannot export this release.
        from scripts.sync_code import head_commit, is_dirty

        if is_dirty(REPO):
            raise ValueError(
                "Review and commit source changes before prepare; git status must be clean"
            )
        prepared_commit = head_commit(REPO)
        prepared_sources = committed_sources(REPO)
        if snapshot is None:
            raise ValueError("Dataset manifest is missing. Prepare local data first")
        # The shared snapshot must support tomorrow's model as well as today's model.
        for model in SFT_MODELS:
            resolved = resolve_config(CONFIG_PATH, root=REPO, model_key=model)
            spec = SFT_MODELS[model]
            suffix = spec["tokens"]
            audit_path = package / f"token_audit_{suffix}.json"
            length_paths = [
                package / f"{split}_token_lengths_{suffix}.jsonl" for split in ("train", "tune")
            ]
            if not all(path.is_file() for path in [audit_path, *length_paths]):
                group = "preflight-gemma" if suffix == "gemma" else "preflight"
                execute(
                    [
                        "uv",
                        "run",
                        "--isolated",
                        "--locked",
                        "--no-default-groups",
                        "--group",
                        group,
                        "python",
                        "-m",
                        "vitext2sql.preparation.token_audit_vi",
                        "--data-dir",
                        data_dir,
                        "--model",
                        resolved["model"]["hf_id"],
                        "--revision",
                        resolved["model"]["revision"],
                        "--tokens",
                        suffix,
                    ]
                )
            audit = json.loads(audit_path.read_text(encoding="utf-8"))
            stack = STACKS[spec["stack"]]
            expected = {
                "model": resolved["model"]["hf_id"],
                "revision": resolved["model"]["revision"],
                "dataset_manifest_sha256": snapshot,
                "transformers_version": stack["transformers"],
                "tokenizers_version": stack["tokenizers"],
            }
            if any(audit.get(key) != value for key, value in expected.items()):
                raise ValueError(f"Stale tokenizer audit for {model}; regenerate it before upload")
            for split, path in zip(("train", "tune"), length_paths, strict=True):
                expected_count = 8162 if split == "train" else 551
                if audit["splits"][split]["samples"] != expected_count:
                    raise ValueError(f"Unexpected tokenizer audit record count for {model}/{split}")
                if file_digest(path) != audit["splits"][split]["lengths_sha256"]:
                    raise ValueError(f"Changed token lengths for {model}/{split}")
        data_plan = execute(
            [
                *UV,
                "python",
                "scripts/modal_train_data.py",
                "--plan",
                "--data-dir",
                data_dir,
            ],
            json_output=True,
        )
        if (
            data_plan["status"] != "READY"
            or data_plan["dataset_manifest_sha256"] != snapshot
            or set(data_plan["token_sets"]) != {"qwen", "gemma"}
        ):
            raise ValueError("Shared data snapshot is not ready for both Qwen and Gemma")
        execute([*job_script, "setup", "--model", args.model])
        if not args.reuse_snapshot:
            execute(
                [
                    *UV,
                    "python",
                    "scripts/modal_train_data.py",
                    "--upload",
                    "--data-dir",
                    data_dir,
                    "--profile",
                    runtime["profile"],
                    "--environment",
                    runtime["environment"],
                    "--volume",
                    runtime["volumes"]["data"],
                ]
            )
        execute([*job_script, "deploy", "--model", args.model])
        execute(
            [
                *job_script,
                "preflight",
                "--model",
                args.model,
                "--snapshot",
                snapshot,
                "--wait",
            ]
        )
        if is_dirty(REPO) or head_commit(REPO) != prepared_commit:
            raise ValueError("Source changed during prepare; commit and prepare again")
        state["snapshot"] = snapshot
        state["prepared_commit"] = prepared_commit
        state["prepared_sources"] = prepared_sources
        state["base_model"] = config["model"]
        persist()
        print("Prepared. Run the train action when ready to start A100 full SFT.")

    elif args.action == "train":
        from scripts.sync_code import head_commit, is_dirty

        state_path.parent.mkdir(parents=True, exist_ok=True)
        with _lock(state_path.parent):
            if state_path.is_file():
                state.update(json.loads(state_path.read_text(encoding="utf-8")))
            if state["train_call_id"] or state.get("submission_pending"):
                raise ValueError(
                    "A training submission is already recorded. Use result, or recover "
                    "its call ID with result --call-id from the Modal dashboard"
                )
            if (
                snapshot is None
                or state.get("snapshot") != snapshot
                or state.get("prepared_sources") != committed_sources(REPO)
                or state.get("prepared_commit") != head_commit(REPO)
            ):
                raise ValueError("Run prepare for the current committed source and snapshot first")
            if is_dirty(REPO):
                raise ValueError("Source changed after prepare. Review, commit and prepare again")
            # If the terminal dies after spawn, do not automatically submit a second costly job.
            state["submission_pending"] = True
            persist()
            result = execute(
                [
                    *job_script,
                    "full",
                    "--model",
                    args.model,
                    "--snapshot",
                    snapshot,
                ],
                json_output=True,
            )
            state["train_call_id"] = result["call_id"]
            state["submission_pending"] = False
            persist()
        print("Full training submitted. Use result to wait/retrieve the run ID.")

    elif args.action == "result":
        call_id = args.call_id or state["train_call_id"]
        if not call_id:
            raise ValueError("No training call ID recorded")
        result = execute(
            [
                *job_script,
                "result",
                "--model",
                args.model,
                "--call-id",
                call_id,
            ],
            json_output=True,
        )
        if PurePosixPath(result["run_dir"]).parts[-2:] != (args.model, result["run_id"]):
            raise ValueError("Call result belongs to a different model or run")
        expected_sources = {
            **state.get("prepared_sources", {}),
            "dataset_manifest_sha256": state.get("snapshot"),
        }
        if result["model"] != state.get("base_model") or result["sources"] != expected_sources:
            raise ValueError("Call result does not match the prepared model, recipe or dataset")
        if (
            result["status"] == "completed"
            and result["global_step"] != resolve_schedule(config, 8162)["total_optimizer_updates"]
        ):
            raise ValueError("Completed call does not match the full 1022-step SFT schedule")
        state["train_call_id"] = call_id
        state["submission_pending"] = False
        state["run_id"] = result["run_id"]
        state["training_status"] = result["status"]
        save_session(state_path.parent / "training_result.json", result, execute=True)
        persist()

    elif args.action == "serve":
        if not state["run_id"] or state.get("training_status") != "completed":
            raise ValueError("Use result and confirm completed training before serve")
        load_dotenv(REPO / ".env")
        api_key = os.environ.get("LLM_API_KEY") or getpass.getpass("Inference API key: ")
        if not api_key:
            raise ValueError("Inference API key is required")
        execute(
            [
                *UV,
                "python",
                "-c",
                "import os,modal; "
                f"modal.Volume.objects.create('vits-adapters', version=2, allow_existing=True, "
                f"environment_name={runtime['environment']!r}); "
                f"modal.Secret.objects.create('vits-vllm', "
                f"{{'VLLM_API_KEY':os.environ['VLLM_API_KEY']}}, allow_existing=True, "
                f"environment_name={runtime['environment']!r})",
            ],
            environment={"VLLM_API_KEY": api_key},
        )
        state["adapters"] = prepare_adapters(
            REPO, args.model, state["run_id"], [511, 1022], execute=True
        )
        state["base_model"] = config["model"]
        persist()
        modules = " ".join(
            f"{args.model}-sft-{step}=/adapters/{args.model}/{state['run_id']}/checkpoint-{step}"
            for step in (511, 1022)
        )
        execute(
            [
                *UV,
                "modal",
                "deploy",
                "notebooks/sft/modal_apps/serve_inference.py",
                *scope,
            ],
            environment={
                "MODEL": args.model,
                "GPU": "L40S",
                "SFT_COMPARISON": "1",
                "APP_SUFFIX": "sft",
                "LORA": modules,
            },
        )
        print("Use select --endpoint <deployment URL>/v1 with the same inference API key.")
        print("If vits-vllm already existed, use its existing key. Its value was not overwritten.")

    elif args.action == "select":
        if not state["run_id"] or state.get("training_status") != "completed":
            raise ValueError("Completed training and its run ID are required")
        endpoint = args.endpoint or state["endpoint"]
        if not endpoint.startswith("https://") or not endpoint.rstrip("/").endswith("/v1"):
            raise ValueError("Pass --endpoint with the HTTPS /v1 URL printed by serve")
        load_dotenv(REPO / ".env")
        api_key = os.environ.get("LLM_API_KEY") or getpass.getpass("Inference API key: ")
        if not api_key:
            raise ValueError("Inference API key is required")
        if state.get("base_model") != config["model"] or set(state.get("adapters", {})) != {
            "511",
            "1022",
        }:
            raise ValueError(
                "Run serve with both verified adapters for the current model revision first"
            )
        state["endpoint_models"] = verify_inference_endpoint(
            endpoint, args.model, config["model"]["hf_id"], state["adapters"], api_key
        )
        state["endpoint"] = endpoint
        persist()
        for step in (511, 1022):
            execute(
                [
                    *evaluation_arguments(
                        REPO, args.model, state["run_id"], step, "tune", data_dir
                    ),
                    "--base-url",
                    endpoint,
                ],
                environment={"LLM_API_KEY": api_key},
            )
        selection = execute(
            [
                *UV,
                "python",
                "scripts/select_sft_checkpoint.py",
                "summarize",
                "--model",
                args.model,
                "--run-id",
                state["run_id"],
            ],
            json_output=True,
        )
        save_session(state_path.parent / "selection.json", selection, execute=True)
        state["selected_step"] = selection["selected_step"]
        persist()
        execute([*UV, "modal", "app", "stop", f"vits-{args.model}-sft", "--yes", *scope])
        print("Tune checkpoint selected and inference app stopped.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted locally. Submitted Modal jobs may still be running.", file=sys.stderr)
        sys.exit(130)
