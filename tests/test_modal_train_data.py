"""Real filesystem validation with tiny isolated snapshots; no Modal or network."""

import builtins
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location(
    "modal_train_data", Path(__file__).resolve().parents[1] / "scripts/modal_train_data.py"
)
data = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(data)


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


def json_file(path, value):
    put(path, data.canonical(value))


def manifest_file(path, value):
    value["manifest_sha256"] = data._digest(
        {key: item for key, item in value.items() if key != "manifest_sha256"}
    )
    json_file(path, value)


@pytest.fixture
def snapshot(tmp_path):
    repo = tmp_path / "repo"
    root = tmp_path / "dataset"
    out = root / data.PACKAGE_DIR
    for relative in (*data.ROOT_SOURCES, *data.CODE_SOURCES.values()):
        put(repo / relative, f"source fixture: {relative}\n")
    for relative in data.DATA_SOURCES:
        put(root / relative, "[]\n")
    sources = {
        **{f"root/{relative}": data.sha256(repo / relative) for relative in data.ROOT_SOURCES},
        **{f"data/{relative}": data.sha256(root / relative) for relative in data.DATA_SOURCES},
    }
    report = {
        "policy": "bird-english-sft-verified-v4",
        "source_sha256": sources[f"data/{data.DATA_SOURCES[0]}"],
        "dev_sha256": sources[f"data/{data.DATA_SOURCES[1]}"],
        "split_sha256": sources[f"root/{data.ROOT_SOURCES[0]}"],
        **{
            f"{key}_sha256": sources[f"root/{relative}"]
            for key, relative in zip(
                ("repairs", "semantic_reviews", "evidence_rules", "column_notes"),
                data.ROOT_SOURCES[1:],
                strict=True,
            )
        },
        "output_sha256": {
            name: data.sha256(root / relative)
            for name, relative in zip(
                ("clean.jsonl", "column_descriptions.jsonl"),
                data.DATA_SOURCES[3:],
                strict=True,
            )
        },
    }
    json_file(root / data.DATA_SOURCES[2], report)
    sources[f"data/{data.DATA_SOURCES[2]}"] = data.sha256(root / data.DATA_SOURCES[2])
    for name in data.PACKAGE_FILES:
        put(out / name, "[]\n")
    put(out / "metadata.jsonl", (root / data.DATA_SOURCES[4]).read_bytes())
    databases = {}
    for number in range(69):
        database = f"db_{number:02}"
        path = root / f"bird/train_databases/{database}/{database}.sqlite"
        put(path, f"SQLite byte-verification fixture {database}\n")
        databases[database] = data.sha256(path)
    manifest = {
        "policy": "bird-vietnamese-sft-verified-v3",
        "version": 3,
        "language": "vi",
        "dataset": "vibird",
        "source_sha256": sources,
        "code_sha256": {
            label: data.sha256(repo / relative) for label, relative in data.CODE_SOURCES.items()
        },
        "output_sha256": {name: data.sha256(out / name) for name in data.OUTPUT_FILES},
        "database_sha256": databases,
    }
    manifest_file(out / "manifest.json", manifest)
    digest = data.sha256(out / "manifest.json")
    json_file(
        out / "token_audit_qwen.json",
        {
            "dataset_manifest_sha256": digest,
            "splits": {
                split: {
                    "source_sha256": manifest["output_sha256"][f"{split}.jsonl"],
                    "index_sha256": manifest["output_sha256"][f"{split}_index.jsonl"],
                    "lengths_sha256": data.sha256(out / f"{split}_token_lengths_qwen.jsonl"),
                }
                for split in ("train", "tune")
            },
        },
    )
    exclusions = {
        "dataset_manifest_sha256": digest,
        "english_report_sha256": sources[f"data/{data.DATA_SOURCES[2]}"],
        "output_sha256": {
            name: data.sha256(out / name)
            for name in ("fit_exclusions.jsonl", "clean_outside_fit.jsonl")
        },
    }
    exclusions["summary_sha256"] = data._digest(exclusions)
    json_file(out / "fit_exclusions_summary.json", exclusions)
    return repo, root


def test_exact_snapshot_inventory_and_private_path_free_marker(snapshot):
    repo, root = snapshot
    put(root / "bird/train_databases/db_00/database_description/large.csv", "never upload")
    put(root / "processed/vibird_sft_en/rejected.jsonl", "never upload")
    put(root / "unrelated/secret.txt", "never upload")
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "READY", plan["errors"]
    assert len(plan["files"]) == 88
    assert len(plan["verified_sources"]) == 11
    assert plan["bytes"]["total"] == sum(item["size"] for item in plan["files"])
    assert set(plan["bytes"]["by_group"]) == {"package", "sources", "sqlite"}
    assert plan["dataset_manifest_sha256"] == data.sha256(root / data.PACKAGE_DIR / "manifest.json")
    assert plan["snapshot_key"] == f"snapshots/{plan['dataset_manifest_sha256']}"
    marker = data.upload_manifest(plan)
    serialized = data.canonical(marker).decode("utf-8")
    assert str(repo) not in serialized and str(root) not in serialized
    assert all(set(item) == {"label", "remote_path", "sha256", "size"} for item in marker["files"])
    paths = [item["remote_path"] for item in marker["files"]]
    assert paths == sorted(paths) and len(set(paths)) == 88
    assert not any(
        path.endswith(".csv") or "rejected" in path or "secret" in path for path in paths
    )


@pytest.mark.parametrize(
    "relative,kind",
    [
        ("processed/vibird_sft_vi/train.jsonl", "output"),
        ("processed/vibird_sft_vi/README.md", "ancillary"),
        ("vibird/vibird_train.json", "raw"),
        ("processed/vibird_sft_en/clean.jsonl", "QA"),
        ("bird/train_databases/db_00/db_00.sqlite", "SQLite"),
    ],
)
def test_missing_required_file_blocks_upload(snapshot, relative, kind):
    repo, root = snapshot
    (root / relative).unlink()
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY", kind
    assert any("Missing regular file" in message for message in plan["errors"])
    with pytest.raises(ValueError, match="NOT_READY"):
        data.upload_manifest(plan)


@pytest.mark.parametrize(
    "where,relative",
    [
        ("data", "processed/vibird_sft_vi/train.jsonl"),
        ("data", "processed/vibird_sft_vi/train_token_lengths_qwen.jsonl"),
        ("data", "bird/train_databases/db_68/db_68.sqlite"),
        ("repo", "splits/vibird_train.json"),
    ],
)
def test_tampered_bound_inputs_are_not_ready(snapshot, where, relative):
    repo, root = snapshot
    put((repo if where == "repo" else root) / relative, "tampered")
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("SHA256 mismatch" in message for message in plan["errors"])


def test_changed_producer_code_is_recorded_for_the_preflight_not_blocked(snapshot):
    # The CPU preflight regenerates every prompt with the current code (training/audit.py).
    repo, root = snapshot
    put(repo / "src/vitext2sql/prompts.py", "changed after the package was frozen")
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "READY", plan["errors"]
    assert plan["code_drift"] == ["vitext2sql/prompts.py"]


def _gemma_token_set(root, names=None):
    names = data.token_files("gemma") if names is None else names
    out = root / data.PACKAGE_DIR
    manifest_sha = data.sha256(out / "manifest.json")
    for split in ("train", "tune"):
        name = f"{split}_token_lengths_gemma.jsonl"
        if name in names:
            put(out / name, f'{{"id": "{split}-gemma"}}\n')
    if "token_audit_gemma.json" in names:
        qwen = json.loads((out / "token_audit_qwen.json").read_bytes())
        qwen["dataset_manifest_sha256"] = manifest_sha
        for split in ("train", "tune"):
            path = out / f"{split}_token_lengths_gemma.jsonl"
            if path.exists():
                qwen["splits"][split]["lengths_sha256"] = data.sha256(path)
        json_file(out / "token_audit_gemma.json", qwen)


def test_complete_gemma_token_set_is_uploaded_with_the_snapshot(snapshot):
    repo, root = snapshot
    _gemma_token_set(root)
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "READY", plan["errors"]
    assert plan["token_sets"] == ["qwen", "gemma"]
    assert len(plan["files"]) == 91
    remote = {item["remote_path"] for item in plan["files"]}
    assert all(f"data/{data.PACKAGE_DIR}/{name}" in remote for name in data.token_files("gemma"))


def test_partial_gemma_token_set_is_not_ready(snapshot):
    repo, root = snapshot
    _gemma_token_set(root, names=("train_token_lengths_gemma.jsonl",))
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("Incomplete gemma token audit" in message for message in plan["errors"])


def test_old_qa_policy_is_explicit_blocker_even_when_manifest_rehashed(snapshot):
    repo, root = snapshot
    report_path = root / data.DATA_SOURCES[2]
    report = json.loads(report_path.read_bytes())
    report["policy"] = "bird-english-sft-verified-v3"
    json_file(report_path, report)
    manifest_path = root / data.PACKAGE_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest["source_sha256"][f"data/{data.DATA_SOURCES[2]}"] = data.sha256(report_path)
    manifest_file(manifest_path, manifest)
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("verified v4 policy" in message for message in plan["errors"])


@pytest.mark.parametrize(
    "database", ["../outside", "/absolute", "db/child", "C:private", "db\\child"]
)
def test_unsafe_database_mapping_is_never_collected(snapshot, database):
    repo, root = snapshot
    path = root / data.PACKAGE_DIR / "manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest["database_sha256"][database] = manifest["database_sha256"].pop("db_00")
    manifest_file(path, manifest)
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("Unsafe database identifier" in message for message in plan["errors"])
    assert not any(item["label"] == f"sqlite/{database}" for item in plan["files"])


@pytest.mark.parametrize(
    "inventory,key",
    [
        ("database_sha256", "db_00"),
        ("output_sha256", "train.jsonl"),
        ("code_sha256", "vitext2sql/prompts.py"),
        ("source_sha256", "data/vibird/vibird_train.json"),
    ],
)
def test_null_digest_cannot_disable_validation(snapshot, inventory, key):
    repo, root = snapshot
    path = root / data.PACKAGE_DIR / "manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest[inventory][key] = None
    manifest_file(path, manifest)
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("Invalid declared SHA256" in message for message in plan["errors"])


def test_incomplete_database_inventory_is_a_blocker(snapshot):
    repo, root = snapshot
    path = root / data.PACKAGE_DIR / "manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest["database_sha256"].pop("db_00")
    manifest_file(path, manifest)
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("exactly 69" in message for message in plan["errors"])


def test_symlinked_input_is_not_accepted(snapshot):
    repo, root = snapshot
    target = root / data.PACKAGE_DIR / "train.jsonl"
    real = root / "elsewhere.jsonl"
    target.replace(real)
    try:
        target.symlink_to(real)
    except OSError:
        pytest.skip("Creating symlinks needs platform privileges")
    plan = data.build_data_plan(repo, root)
    assert plan["status"] == "NOT_READY"
    assert any("Symlinked input" in message for message in plan["errors"])


def test_plan_and_help_do_not_import_modal(snapshot, monkeypatch, capsys):
    repo, root = snapshot
    original = builtins.__import__

    def no_modal(name, *args, **kwargs):
        if name == "modal" or name.startswith("modal."):
            raise AssertionError("plan imported Modal")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_modal)
    assert data.main(["--repo", str(repo), "--data-dir", str(root), "--plan"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "READY"
    with pytest.raises(SystemExit) as exit_info:
        data.main(["--help"])
    assert exit_info.value.code == 0


class MemoryVolume:
    """Model create-only writes and batch boundaries, not Modal execution."""

    def __init__(self):
        self.files = {}
        self.batches = []
        self.after_batch = None

    def iterdir(self, path, recursive):
        assert not recursive
        prefix = path.strip("/")
        children = set()
        for name in self.files:
            if not prefix:
                children.add(name.split("/")[0])
            elif name.startswith(prefix + "/"):
                children.add(prefix + "/" + name[len(prefix) + 1 :].split("/")[0])
        return [SimpleNamespace(path=name) for name in sorted(children)]

    def batch_upload(self, force):
        assert force is False
        volume = self

        class Batch:
            def __enter__(self):
                self.pending = {}
                return self

            def put_file(self, source, destination):
                key = destination.lstrip("/")
                if key in volume.files:
                    raise FileExistsError(key)
                self.pending[key] = (
                    source.read() if hasattr(source, "read") else Path(source).read_bytes()
                )

            def __exit__(self, exc_type, exc, tb):
                if exc_type is None:
                    volume.files.update(self.pending)
                    volume.batches.append(tuple(self.pending))
                    if volume.after_batch:
                        volume.after_batch()

        return Batch()


@pytest.fixture
def transport(monkeypatch):
    volume = MemoryVolume()
    calls = []
    module = ModuleType("modal")
    config_module = ModuleType("modal.config")

    def get(key, *, profile, use_env):
        assert profile == "explicit-profile" and use_env is False
        return {"token_id": "fixture-id", "token_secret": "fixture-secret"}[key]

    def from_name(name, **kwargs):
        calls.append((name, kwargs))
        return volume

    config_module.config = SimpleNamespace(get=get)
    module.Client = SimpleNamespace(
        from_credentials=lambda token_id, token_secret: "explicit-client"
    )
    module.Volume = SimpleNamespace(from_name=from_name)
    monkeypatch.setitem(sys.modules, "modal", module)
    monkeypatch.setitem(sys.modules, "modal.config", config_module)
    return volume, calls


def upload(snapshot):
    return data.upload_data(
        *snapshot,
        profile="explicit-profile",
        environment="explicit-env",
        volume_name="fixture-volume",
    )


def test_upload_markers_are_ordered_immutable_and_honest(snapshot, transport):
    volume, _ = transport
    result = upload(snapshot)
    assert result["status"] == "UPLOADED"
    prefix = result["snapshot_key"]
    assert volume.batches[-1] == (f"{prefix}/READY.json",)
    marker = volume.files[f"{prefix}/upload_manifest.json"]
    ready = json.loads(volume.files[f"{prefix}/READY.json"])
    assert ready["upload_manifest_sha256"] == hashlib.sha256(marker).hexdigest()
    for item in json.loads(marker)["files"]:
        content = volume.files[f"{prefix}/{item['remote_path']}"]
        assert len(content) == item["size"]
        assert hashlib.sha256(content).hexdigest() == item["sha256"]
    before = dict(volume.files)
    with pytest.raises(ValueError, match="already exists"):
        upload(snapshot)
    assert volume.files == before


def test_partial_existing_snapshot_refuses_filename_only_resume(snapshot, transport):
    volume, _ = transport
    plan = data.build_data_plan(*snapshot)
    volume.files[f"{plan['snapshot_key']}/data/partial.sqlite"] = b"wrong bytes"
    with pytest.raises(ValueError, match="already exists"):
        upload(snapshot)
    assert not volume.batches


def test_mutation_during_upload_leaves_no_ready_marker(snapshot, transport):
    volume, _ = transport
    _, root = snapshot
    volume.after_batch = lambda: put(
        root / data.PACKAGE_DIR / "train.jsonl", "changed during upload"
    )
    with pytest.raises(ValueError, match="changed during upload"):
        upload(snapshot)
    assert len(volume.batches) == 1
    assert not any(path.endswith("READY.json") for path in volume.files)


def test_invalid_local_plan_never_touches_sdk(snapshot, monkeypatch):
    repo, root = snapshot
    (root / "bird/train_databases/db_00/db_00.sqlite").unlink()
    monkeypatch.setitem(sys.modules, "modal", None)
    with pytest.raises(ValueError, match="NOT_READY"):
        upload(snapshot)
