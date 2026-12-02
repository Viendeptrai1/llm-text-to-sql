"""Plan the exact Vietnamese SFT snapshot locally; upload only with --upload.

No Modal import, network request, SQL execution, or data mutation occurs in plan mode.
A READY marker records a completed upload, not remote byte attestation: the runtime
must independently hash the snapshot before preflight or training.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

PACKAGE_DIR = "processed/vibird_sft_vi"
OUTPUT_FILES = (
    "train.jsonl",
    "train_index.jsonl",
    "tune.jsonl",
    "tune_index.jsonl",
    "metadata.jsonl",
    "review.jsonl",
)
PACKAGE_FILES = (
    *OUTPUT_FILES,
    "manifest.json",
    "README.md",
    "fit_exclusions.jsonl",
    "fit_exclusions_summary.json",
    "clean_outside_fit.jsonl",
    "train_token_lengths_qwen.jsonl",
    "tune_token_lengths_qwen.jsonl",
    "token_audit_qwen.json",
)
ROOT_SOURCES = (
    "splits/vibird_train.json",
    "notebooks/data_preparation/curated_repairs.json",
    "notebooks/data_preparation/semantic_review.json",
    "notebooks/data_preparation/verified_evidence_rules.json",
    "notebooks/data_preparation/verified_column_notes.json",
)
DATA_SOURCES = (
    "vibird/vibird_train.json",
    "vibird/vibird_dev.json",
    "processed/vibird_sft_en/report.json",
    "processed/vibird_sft_en/clean.jsonl",
    "processed/vibird_sft_en/column_descriptions.jsonl",
)
# This is the producer's _code_hashes inventory, rooted in the explicitly selected
# checkout rather than imports from whichever vitext2sql happens to be installed.
CODE_SOURCES = {
    "vietnamese_sft.py": "src/vitext2sql/preparation/vietnamese_sft.py",
    **{
        f"vitext2sql/{name}.py": f"src/vitext2sql/{name}.py"
        for name in ("data", "prompts", "column_descriptions", "schema", "executor")
    },
}
# Other base models' token audits (preparation/token_audit_vi.py --tokens <name>): uploaded
# when the package holds the complete set, so that model can train on this snapshot.
OPTIONAL_TOKENS = ("gemma",)


def token_files(tokens):
    return (
        f"train_token_lengths_{tokens}.jsonl",
        f"tune_token_lengths_{tokens}.jsonl",
        f"token_audit_{tokens}.json",
    )


UPLOAD_VERIFICATION = "local-sha256-upload-completed; remote-bytes-not-attested"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
DATABASE = re.compile(r"[A-Za-z0-9_-]+\Z")
_UNDECLARED = object()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def sha256(path: Path) -> str:
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError(f"Symlinked input is forbidden: {path}")
    if not path.is_file():
        raise ValueError(f"Missing regular file: {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _object(path: Path) -> dict:
    sha256(path)  # Check path safety before opening even an invalid JSON file.
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def _digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def build_data_plan(repo: Path, data_dir: Path) -> dict:
    """Return a read-only, fail-closed plan, collecting actionable local blockers.

    READY means all local upload prerequisites passed, not training readiness or
    remote verification. Tokenizer/SQL-independent training audits run remotely.
    Only the fixed upload allowlist is considered; unrelated files are never walked.
    """
    repo, data_dir = Path(repo).absolute(), Path(data_dir).absolute()
    errors, files, verified = [], [], []
    plan = {
        "version": 1,
        "status": "NOT_READY",
        "dataset_manifest_sha256": None,
        "snapshot_key": None,
        "files": files,
        "verified_sources": verified,
        "errors": errors,
        "token_sets": ["qwen"],
        "code_drift": [],
        "bytes": {"total": 0, "by_group": {}},
        "remote_verification": "not-performed",
    }

    def issue(message):
        errors.append(str(message))

    def check(path, label, expected=_UNDECLARED, remote=None, group=None):
        try:
            digest = sha256(path)
            if expected is not _UNDECLARED:
                if not isinstance(expected, str) or not SHA256.fullmatch(expected):
                    raise ValueError(f"Invalid declared SHA256: {label}")
                if digest != expected:
                    raise ValueError(f"SHA256 mismatch: {label}")
            record = {
                "label": label,
                "local_path": str(path),
                "sha256": digest,
                "size": path.stat().st_size,
            }
            if remote is None:
                verified.append(record)
            else:
                record["remote_path"] = remote
                files.append(record)
                counts = plan["bytes"]
                counts["total"] += record["size"]
                counts["by_group"][group] = counts["by_group"].get(group, 0) + record["size"]
            return digest
        except (OSError, ValueError) as exc:
            issue(exc)
            return None

    def load(path, label):
        try:
            return _object(path)
        except (OSError, ValueError) as exc:
            issue(f"{label}: {exc}")
            return {}

    out = data_dir / PACKAGE_DIR
    manifest_path = out / "manifest.json"
    manifest = load(manifest_path, "Vietnamese manifest")
    manifest_sha = check(
        manifest_path,
        "package/manifest.json",
        remote=f"data/{PACKAGE_DIR}/manifest.json",
        group="package",
    )
    if manifest_sha:
        plan["dataset_manifest_sha256"] = manifest_sha
        plan["snapshot_key"] = f"snapshots/{manifest_sha}"
    if (
        manifest.get("version") != 3
        or manifest.get("policy") != "bird-vietnamese-sft-verified-v3"
        or manifest.get("dataset") != "vibird"
        or manifest.get("language") != "vi"
        or manifest.get("manifest_sha256")
        != _digest({key: value for key, value in manifest.items() if key != "manifest_sha256"})
    ):
        issue("Vietnamese manifest must be active VI v3 with a valid self-hash")

    def inventory(key, expected):
        value = manifest.get(key)
        if not isinstance(value, dict) or set(value) != set(expected):
            issue(f"Invalid manifest {key} inventory")
            return value if isinstance(value, dict) else {}
        return value

    outputs = inventory("output_sha256", OUTPUT_FILES)
    sources = inventory(
        "source_sha256",
        [*(f"root/{name}" for name in ROOT_SOURCES), *(f"data/{name}" for name in DATA_SOURCES)],
    )
    code = inventory("code_sha256", CODE_SOURCES)
    # Producer code may change after the package is frozen: training reads the frozen
    # prompts, and the CPU preflight then regenerates every prompt with the current code
    # and refuses any difference (training/audit.py). Record the drift; do not block.
    for label, relative in CODE_SOURCES.items():
        if label not in code:
            issue(f"Missing declared code provenance: {label}")
        declared = code.get(label)
        if not isinstance(declared, str) or not SHA256.fullmatch(declared):
            issue(f"Invalid declared SHA256: code/{label}")
        digest = check(repo / relative, f"code/{label}")
        if digest is not None and digest != declared:
            plan["code_drift"].append(label)
    for relative in ROOT_SOURCES:
        label = f"root/{relative}"
        if label not in sources:
            issue(f"Missing declared source provenance: {label}")
        check(repo / relative, label, sources.get(label))
    for relative in DATA_SOURCES:
        label = f"data/{relative}"
        if label not in sources:
            issue(f"Missing declared source provenance: {label}")
        check(data_dir / relative, label, sources.get(label), f"data/{relative}", "sources")
    for name in PACKAGE_FILES:
        if name != "manifest.json":
            check(
                out / name,
                f"package/{name}",
                outputs.get(name, _UNDECLARED),
                f"data/{PACKAGE_DIR}/{name}",
                "package",
            )
    if outputs.get("metadata.jsonl") != sources.get(f"data/{DATA_SOURCES[4]}"):
        issue("Vietnamese metadata differs from English QA metadata provenance")

    report = load(data_dir / DATA_SOURCES[2], "English QA report")
    if report.get("policy") != "bird-english-sft-verified-v4":
        issue(
            "English QA report must be rebuilt with verified v4 policy (old QA is not uploadable)"
        )
    report_sources = {
        "source_sha256": sources.get(f"data/{DATA_SOURCES[0]}"),
        "dev_sha256": sources.get(f"data/{DATA_SOURCES[1]}"),
        "split_sha256": sources.get(f"root/{ROOT_SOURCES[0]}"),
        **{
            f"{key}_sha256": sources.get(f"root/{relative}")
            for key, relative in zip(
                ("repairs", "semantic_reviews", "evidence_rules", "column_notes"),
                ROOT_SOURCES[1:],
                strict=True,
            )
        },
    }
    for name, digest in report_sources.items():
        if digest is None or report.get(name) != digest:
            issue(f"English QA source provenance mismatch: {name}")
    report_outputs = report.get("output_sha256", {})
    if not isinstance(report_outputs, dict):
        report_outputs = {}
    for name, relative in zip(
        ("clean.jsonl", "column_descriptions.jsonl"), DATA_SOURCES[3:], strict=True
    ):
        if sources.get(f"data/{relative}") is None or report_outputs.get(name) != sources.get(
            f"data/{relative}"
        ):
            issue(f"English QA output provenance mismatch: {name}")

    def token_set(tokens, label_prefix):
        token_audit = load(out / f"token_audit_{tokens}.json", f"Token audit ({tokens})")
        if token_audit.get("dataset_manifest_sha256") != manifest_sha or not manifest_sha:
            issue(f"Token audit dataset manifest binding mismatch ({tokens})")
        splits = token_audit.get("splits", {})
        if not isinstance(splits, dict):
            splits = {}
        for split in ("train", "tune"):
            cached = splits.get(split, {})
            if not isinstance(cached, dict):
                cached = {}
            for key, name in (
                ("source_sha256", f"{split}.jsonl"),
                ("index_sha256", f"{split}_index.jsonl"),
            ):
                if cached.get(key) != outputs.get(name) or name not in outputs:
                    issue(f"Token audit source/index binding mismatch ({tokens}): {split}/{key}")
            check(
                out / f"{split}_token_lengths_{tokens}.jsonl",
                f"{label_prefix}{split}",
                cached.get("lengths_sha256"),
            )
            if not isinstance(cached.get("lengths_sha256"), str):
                issue(f"Missing token length provenance ({tokens}): {split}")

    token_set("qwen", "token-lengths/")
    for tokens in OPTIONAL_TOKENS:
        names = token_files(tokens)
        present = [(out / name).exists() for name in names]
        if not any(present):
            continue
        if not all(present):
            issue(f"Incomplete {tokens} token audit; regenerate all of {', '.join(names)}")
            continue
        for name in names:
            check(
                out / name, f"package/{name}", remote=f"data/{PACKAGE_DIR}/{name}", group="package"
            )
        token_set(tokens, f"token-lengths-{tokens}/")
        plan["token_sets"].append(tokens)
    exclusions = load(out / "fit_exclusions_summary.json", "Fit exclusion summary")
    if exclusions.get("dataset_manifest_sha256") != manifest_sha or not manifest_sha:
        issue("Fit exclusion dataset manifest binding mismatch")
    if exclusions.get("english_report_sha256") != sources.get(f"data/{DATA_SOURCES[2]}"):
        issue("Fit exclusion English report binding mismatch")
    if exclusions.get("summary_sha256") != _digest(
        {key: value for key, value in exclusions.items() if key != "summary_sha256"}
    ):
        issue("Fit exclusion summary self-hash mismatch")
    excluded_outputs = exclusions.get("output_sha256", {})
    if not isinstance(excluded_outputs, dict):
        excluded_outputs = {}
    for name in ("fit_exclusions.jsonl", "clean_outside_fit.jsonl"):
        check(out / name, f"exclusion-output/{name}", excluded_outputs.get(name))
        if name not in excluded_outputs:
            issue(f"Missing fit exclusion provenance: {name}")

    databases = manifest.get("database_sha256")
    if not isinstance(databases, dict):
        issue("Missing declared database hashes")
        databases = {}
    if len(databases) != 69:
        issue(f"Expected exactly 69 declared training SQLite databases; found {len(databases)}")
    for database, digest in sorted(databases.items()):
        if not isinstance(database, str) or not DATABASE.fullmatch(database):
            issue(f"Unsafe database identifier: {database!r}")
            continue
        relative = f"bird/train_databases/{database}/{database}.sqlite"
        check(data_dir / relative, f"sqlite/{database}", digest, f"data/{relative}", "sqlite")
    files.sort(key=lambda item: item["remote_path"])
    # Ancillary checks are not source files; expose root/code provenance separately.
    verified[:] = [record for record in verified if record["label"].startswith(("root/", "code/"))]
    if not errors and len(files) == 88 + 3 * (len(plan["token_sets"]) - 1):
        plan["status"] = "READY"
    return plan


def upload_manifest(plan: dict) -> dict:
    if plan.get("status") != "READY" or plan.get("errors"):
        raise ValueError("Dataset is NOT_READY; upload is forbidden")
    return {
        "version": 1,
        "dataset_manifest_sha256": plan["dataset_manifest_sha256"],
        "files": [
            {key: item[key] for key in ("label", "remote_path", "sha256", "size")}
            for item in plan["files"]
        ],
    }


def upload_data(
    repo: Path, data_dir: Path, *, profile: str, environment: str, volume_name: str
) -> dict:
    """Re-plan before SDK import, refuse existing snapshots, publish READY last.

    Partial snapshots require explicit inspection/removal before retry; never
    change the training data or its manifest hash just to obtain a new prefix.
    """
    plan = build_data_plan(repo, data_dir)
    marker = upload_manifest(plan)
    if not profile or not environment or not volume_name:
        raise ValueError("Explicit Modal profile, environment, and volume are required")
    os.environ["MODAL_PROFILE"] = profile
    os.environ["MODAL_ENVIRONMENT"] = environment
    import modal
    from modal.config import config

    token_id = config.get("token_id", profile=profile, use_env=False)
    token_secret = config.get("token_secret", profile=profile, use_env=False)
    if not token_id or not token_secret:
        raise ValueError(f"Modal profile has no API token credentials: {profile}")
    client = modal.Client.from_credentials(token_id, token_secret)
    volume = modal.Volume.from_name(
        volume_name, environment_name=environment, create_if_missing=False, version=2, client=client
    )
    prefix = plan["snapshot_key"]
    # Listing the root also rejects incomplete snapshots without depending on the
    # SDK's missing-path exception semantics. No remote writes have happened yet.
    if any(entry.path.strip("/") == "snapshots" for entry in volume.iterdir("/", recursive=False)):
        if any(
            entry.path.strip("/") == prefix
            for entry in volume.iterdir("/snapshots", recursive=False)
        ):
            raise ValueError(
                f"Immutable snapshot already exists: {prefix}; "
                "refusing overwrite or filename-only resume"
            )
    manifest_bytes = canonical(marker)
    with volume.batch_upload(force=False) as batch:
        for item in plan["files"]:
            # SDK cannot attest uploaded bytes; a changing source also must not
            # produce a success marker. Check again after upload below.
            batch.put_file(item["local_path"], f"/{prefix}/{item['remote_path']}")
        batch.put_file(io.BytesIO(manifest_bytes), f"/{prefix}/upload_manifest.json")
    after = build_data_plan(repo, data_dir)
    if after.get("status") != "READY" or canonical(upload_manifest(after)) != manifest_bytes:
        raise ValueError("Local inputs changed during upload; READY was not published")
    ready = {
        "version": 1,
        "dataset_manifest_sha256": plan["dataset_manifest_sha256"],
        "upload_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "verification": UPLOAD_VERIFICATION,
    }
    with volume.batch_upload(force=False) as batch:
        batch.put_file(io.BytesIO(canonical(ready)), f"/{prefix}/READY.json")
    return {
        "status": "UPLOADED",
        "snapshot_key": prefix,
        "ready": ready,
        "remote_verification": "not-performed; required at runtime",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--data-dir", type=Path, help="Default: <repo>/data (or VITS_DATA_DIR)")
    settings = _object(
        Path(__file__).resolve().parents[1] / "notebooks/sft/configs/modal_training_runtime.json"
    )
    from vitext2sql.modal_training import resolve_runtime_settings

    settings = resolve_runtime_settings(settings, os.environ.get("VITS_SFT_MODEL"))
    parser.add_argument("--profile", default=settings["profile"])
    parser.add_argument("--environment", default=settings["environment"])
    parser.add_argument("--volume", default=settings["volumes"]["data"])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--plan", action="store_true", help="Local validation only (the default)")
    action.add_argument(
        "--upload", action="store_true", help="Upload only after strict local validation"
    )
    args = parser.parse_args(argv)
    data_dir = args.data_dir or Path(os.environ.get("VITS_DATA_DIR", args.repo / "data"))
    if args.upload:
        try:
            result = upload_data(
                args.repo,
                data_dir,
                profile=args.profile,
                environment=args.environment,
                volume_name=args.volume,
            )
        except (OSError, ValueError, ImportError) as exc:
            result = {"status": "NOT_READY", "errors": [str(exc)]}
    else:
        result = build_data_plan(args.repo, data_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("READY", "UPLOADED") else 1


if __name__ == "__main__":
    sys.exit(main())
