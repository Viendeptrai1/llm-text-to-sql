"""Consumer-visible CPU provenance and inventory tests; never load ML weights."""

import builtins
import hashlib
import importlib.util
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from vitext2sql.training import metadata as metadata


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value), encoding="utf-8")


def tree(path):
    """Compare visible metadata bytes, without incidental UUID/time assertions."""
    return {
        file.relative_to(path).as_posix(): file.read_bytes()
        for file in Path(path).rglob("*")
        if file.is_file() and not file.is_symlink()
    }


@pytest.fixture
def git_root(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("Git executable required for isolated provenance fixture")
    root = tmp_path / "repository"
    root.mkdir()
    (root / "src").mkdir()
    (root / "src" / "model.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    (root / ".gitignore").write_text(".env\ndata/\noutputs/\n", encoding="utf-8")
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(
        GIT_AUTHOR_NAME="Fixture",
        GIT_AUTHOR_EMAIL="fixture@example.invalid",
        GIT_COMMITTER_NAME="Fixture",
        GIT_COMMITTER_EMAIL="fixture@example.invalid",
        GIT_AUTHOR_DATE="2025-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2025-01-01T00:00:00Z",
    )
    for command in (
        ["init", "--quiet"],
        ["add", "."],
        ["-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "fixture"],
    ):
        subprocess.run(
            ["git", "-C", str(root), *command], env=environment, check=True, capture_output=True
        )
    return root


@pytest.fixture
def inputs():
    return {
        "config": {
            "model": {"key": "qwen", "hf_id": "Qwen/fixture", "revision": "a" * 40},
            "lora": {
                "target_modules": ["q_proj", "v_proj"],
                "r": 8,
                "lora_alpha": 16,
                "lora_dropout": 0.05,
            },
            "schedule": {"train_samples": 3, "total_optimizer_updates": 2},
        },
        "data": {
            "fingerprint": "b" * 64,
            "counts": {"train": 3, "tune": 2},
            "tokenizer": {
                "chat_template_sha256": hashlib.sha256(
                    json.dumps("{{ messages }}", ensure_ascii=False, sort_keys=True).encode()
                ).hexdigest(),
            },
        },
        "code": {
            "git_commit": "c" * 40,
            "dirty": False,
            "status": "verified",
            "fingerprint": "d" * 64,
        },
        "environment": {"gpus": None, "gpu_reason": "not_available"},
    }


@pytest.fixture
def examples():
    return [{"id": "vibird:1", "target": "SELECT 1", "supervised_tokens": 4}]


@pytest.fixture
def prepared(tmp_path, inputs, examples):
    return metadata.create_attempt(tmp_path / "runs", inputs, examples)


def checkpoint(prepared, *, name="checkpoint-2"):
    """Build real files for inventory tests, not a claim of optimizer restoration."""
    path = Path(prepared["run_dir"]) / name
    path.mkdir()
    header = json.dumps(
        {"fixture.lora_A.weight": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}
    ).encode()
    header += b" " * ((8 - len(header) % 8) % 8)
    (path / "adapter_model.safetensors").write_bytes(
        struct.pack("<Q", len(header)) + header + struct.pack("<f", 1.0)
    )
    write_json(
        path / "adapter_config.json",
        {
            "peft_type": "LORA",
            "base_model_name_or_path": "Qwen/fixture",
            "revision": "a" * 40,
            "target_modules": ["q_proj", "v_proj"],
            "r": 8,
            "lora_alpha": 16,
            "lora_dropout": 0.05,
        },
    )
    write_json(path / "trainer_state.json", {"global_step": 2, "epoch": 0.5})
    write_json(path / "tokenizer.json", {"version": "1.0"})
    write_json(path / "tokenizer_config.json", {"chat_template": "{{ messages }}"})
    write_json(path / "special_tokens_map.json", {"eos_token": "<eos>"})
    for name in ("optimizer.pt", "scheduler.pt", "rng_state.pth"):
        (path / name).write_bytes(b"opaque saved state fixture, never deserialized")
    return path


def resume(prepared, inputs, examples, checkpoint_dir):
    return metadata.create_attempt(
        Path(prepared["run_dir"]).parent,
        inputs,
        examples,
        run_dir=Path(prepared["run_dir"]),
        resume_from=checkpoint_dir,
    )


def test_transformers5_tokenizer_config_can_replace_legacy_special_token_map(prepared):
    saved = checkpoint(prepared)
    (saved / "special_tokens_map.json").unlink()
    write_json(
        saved / "tokenizer_config.json",
        {
            "chat_template": "{{ messages }}",
            "eos_token": "<eos>",
            "pad_token": "<pad>",
        },
    )
    metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    assert metadata._verify_checkpoint(
        Path(prepared["run_dir"]), saved, metadata._load_run(Path(prepared["run_dir"]))
    )


def test_missing_both_special_token_representations_is_rejected(prepared):
    saved = checkpoint(prepared)
    (saved / "special_tokens_map.json").unlink()
    with pytest.raises(metadata.MetadataError, match="special token configuration"):
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)


@pytest.mark.parametrize("wrong_scope", [False, True])
def test_gemma_checkpoint_uses_exact_text_decoder_lora_scope(
    tmp_path, inputs, examples, wrong_scope
):
    from vitext2sql.training.config import lora_targets

    inputs["config"]["model_key"] = "gemma-4-e4b"
    inputs["config"]["model"]["key"] = "gemma-4-e4b"
    prepared = metadata.create_attempt(tmp_path / "runs", inputs, examples)
    saved = checkpoint(prepared)
    adapter = read_json(saved / "adapter_config.json")
    adapter["target_modules"] = ".*q_proj" if wrong_scope else lora_targets(inputs["config"])
    write_json(saved / "adapter_config.json", adapter)
    if wrong_scope:
        with pytest.raises(metadata.MetadataError, match="LoRA configuration"):
            metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    else:
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)


def test_digest_is_order_stable_unicode_sensitive_and_rejects_non_json():
    assert metadata.canonical_digest({"b": 2, "a": "Việt"}) == metadata.canonical_digest(
        {"a": "Việt", "b": 2}
    )
    assert metadata.canonical_digest({"a": "Việt"}) != metadata.canonical_digest({"a": "Viet"})
    for value in ({"x": float("nan")}, {"path": Path("secret")}, {"x": float("inf")}):
        with pytest.raises(metadata.MetadataError):
            metadata.canonical_digest(value)


def test_clean_git_snapshot_ignores_spoofed_environment_and_secret_contents(git_root, monkeypatch):
    monkeypatch.setenv("VITS_GIT_COMMIT", "f" * 40)
    monkeypatch.setenv("VITS_GIT_DIRTY", "0")
    monkeypatch.setenv("GIT_DIR", str(git_root / "not-a-repository"))
    monkeypatch.setenv("HF_TOKEN", "do-not-log-this-token")
    (git_root / ".env").write_text("HF_TOKEN=do-not-log-this-token\n")
    snapshot = metadata.code_snapshot(git_root)
    assert snapshot["dirty"] is False
    assert snapshot["git_commit"] != "f" * 40
    assert len(snapshot["git_commit"]) in (40, 64)
    assert snapshot["source_sha256"]["uv.lock"] == snapshot["lock_sha256"]
    assert ".env" not in snapshot["source_sha256"]
    assert "do-not-log-this-token" not in json.dumps(snapshot)
    assert snapshot["release_manifest_sha256"] is None


def test_dirty_and_untracked_code_requires_explicit_inspection_and_changes_digest(git_root):
    clean = metadata.code_snapshot(git_root)
    extra = git_root / "src" / "untracked.py"
    extra.write_text("VALUE = 2\n")
    with pytest.raises(metadata.MetadataError, match="inspection"):
        metadata.code_snapshot(git_root)
    first = metadata.code_snapshot(git_root, inspection=True)
    assert first["dirty"] is True and first["status"] == "inspection"
    assert "src/untracked.py" in first["source_sha256"]
    assert first["fingerprint"] != clean["fingerprint"]
    extra.write_text("VALUE = 3\n")
    assert metadata.code_snapshot(git_root, inspection=True)["fingerprint"] != first["fingerprint"]
    extra.unlink()
    (git_root / "src" / "model.py").unlink()
    deleted = metadata.code_snapshot(git_root, inspection=True)
    assert "src/model.py" not in deleted["source_sha256"]


def test_allowed_source_does_not_hash_private_artifacts(git_root):
    (git_root / "src" / ".env.private").write_text("PASSWORD=private")
    (git_root / "src" / "credentials.json").write_text('{"token":"private"}')
    (git_root / "src" / "weights").mkdir()
    (git_root / "src" / "weights" / "large.bin").write_bytes(b"private")
    result = metadata.code_snapshot(git_root, inspection=True)
    assert set(result["source_sha256"]) == {".gitignore", "src/model.py", "uv.lock"}
    assert "private" not in json.dumps(result)


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Sync releases use Linux modes/symlinks"
)
def test_release_snapshot_verifies_pinned_older_release_without_following_current(tmp_path):
    specification = importlib.util.spec_from_file_location(
        "fixture_sync_remote",
        Path(__file__).resolve().parents[1] / "scripts" / "sync_remote.py",
    )
    remote = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(remote)
    root = tmp_path / "remote"
    root.mkdir()
    (root / "data").mkdir()
    (root / "outputs").mkdir()

    def archive(payload):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w") as bundle:
            for name, content in {"src/model.py": payload, "uv.lock": b"version = 1\n"}.items():
                member = tarfile.TarInfo(name)
                member.size, member.mode = len(content), 0o644
                bundle.addfile(member, io.BytesIO(content))
        output.seek(0)
        return output

    old = remote.deploy(root, "a" * 40, archive(b"old\n"))
    remote.deploy(root, "b" * 40, archive(b"new\n"))
    release = Path(old["release"])
    result = metadata.code_snapshot(release)
    assert result["git_commit"] == "a" * 40
    assert result["kind"] == "release" and result["dirty"] is False
    assert result["release_manifest_sha256"] is not None
    (release / "src" / "model.py").write_bytes(b"tampered\n")
    with pytest.raises(ValueError):
        metadata.code_snapshot(release)


def test_environment_uses_package_metadata_and_does_not_import_torch(tmp_path, monkeypatch):
    original_import = builtins.__import__

    def forbid_torch(name, *args, **kwargs):
        if name.split(".")[0] in {"torch", "transformers", "peft"}:
            raise AssertionError("ML libraries must not be imported for metadata")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", forbid_torch)
    monkeypatch.setattr(metadata.shutil, "which", lambda name: None)
    monkeypatch.setenv("PRIVATE_INDEX_URL", "https://user:secret@example.invalid")
    result = metadata.environment_snapshot(tmp_path / "not-created")
    assert not (tmp_path / "not-created").exists()
    assert result["gpus"] is None and result["gpu_reason"]
    assert result["gpu_smoke"]["status"] == "not_run"
    assert set(result["packages"]) >= {"torch", "transformers", "tokenizers", "peft", "jinja2"}
    assert result["disk"]["total_bytes"] > 0
    assert "secret" not in json.dumps(result)
    metadata.canonical_digest(result)


def test_new_runs_are_unique_immutable_and_not_training_ready(tmp_path, inputs, examples):
    first = metadata.create_attempt(tmp_path / "runs", inputs, examples)
    before = tree(first["run_dir"])
    second = metadata.create_attempt(tmp_path / "runs", inputs, examples)
    assert first["run_id"] != second["run_id"]
    assert first["attempt_id"] != second["attempt_id"]
    assert first["fingerprint"] == second["fingerprint"]
    assert tree(first["run_dir"]) == before
    run = read_json(Path(first["run_dir"]) / "run.json")
    attempt = read_json(Path(first["attempt_dir"]) / "attempt.json")
    assert run["status"] == first["status"] == "prepared"
    assert run["config"] == inputs["config"] and "environment" not in run
    assert attempt["runtime_model"]["status"] == "not_observed"
    assert attempt["runtime_model"]["base_frozen"] is None
    assert attempt["runtime_model"]["total_parameters"] is None
    assert attempt["runtime_model"]["reason"] == "model_not_loaded"
    assert attempt["resume_from"] is None and attempt["resume"] is None
    assert read_json(Path(first["run_dir"]) / "mask_examples.json") == examples


def test_invalid_inputs_fail_before_creating_output(tmp_path, inputs, examples):
    output = tmp_path / "runs"
    inputs["code"]["dirty"] = True
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(output, inputs, examples)
    assert not output.exists()
    inputs["code"]["dirty"] = False
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(output, inputs, examples, run_dir=tmp_path / "missing")
    assert not output.exists()
    inputs["config"]["bad"] = float("nan")
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(output, inputs, examples)
    assert not output.exists()


def test_inspection_is_persistently_distinguished_from_prepared(tmp_path, inputs, examples):
    inputs["code"].update(dirty=True, status="inspection")
    created = metadata.create_attempt(tmp_path / "runs", inputs, examples, inspection=True)
    assert created["status"] == "inspection"
    assert read_json(Path(created["run_dir"]) / "run.json")["mode"] == "inspection"


def test_publication_failure_leaves_no_partial_run(tmp_path, inputs, examples, monkeypatch):
    def fail_publication(source, destination):
        raise OSError("simulated interrupted rename")

    monkeypatch.setattr(metadata.os, "rename", fail_publication)
    with pytest.raises(OSError, match="interrupted"):
        metadata.create_attempt(tmp_path / "runs", inputs, examples)
    assert list((tmp_path / "runs").iterdir()) == []


def test_operation_lock_never_overwrites_an_existing_user_file(tmp_path, inputs, examples):
    output = tmp_path / "runs"
    output.mkdir()
    lock = output / ".metadata.lock"
    lock.write_bytes(b"user content")
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(output, inputs, examples)
    assert lock.read_bytes() == b"user content"
    assert list(output.iterdir()) == [lock]


def test_checkpoint_inventory_resume_is_append_only_not_a_restore(prepared, inputs, examples):
    run_dir = Path(prepared["run_dir"])
    saved = checkpoint(prepared)
    manifest_path = metadata.write_checkpoint_manifest(run_dir, saved)
    run_bytes = (run_dir / "run.json").read_bytes()
    original_attempt = tree(prepared["attempt_dir"])
    manifest = read_json(manifest_path)
    assert manifest["status"] == "complete"
    assert set(manifest["files"]) == {path.name for path in saved.iterdir()} - {
        "checkpoint_manifest.json"
    }
    assert (
        manifest["files"]["optimizer.pt"]["sha256"]
        == hashlib.sha256((saved / "optimizer.pt").read_bytes()).hexdigest()
    )
    inputs["environment"] = {"gpus": None, "gpu_reason": "different CPU host"}
    result = resume(prepared, inputs, examples, saved)
    assert result["run_id"] == prepared["run_id"]
    assert result["attempt_id"] != prepared["attempt_id"]
    assert result["resume"]["status"] == "inventory_verified_only"
    assert result["resume"]["restored"] is False
    assert result["resume"]["trainer_state"] == {"global_step": 2, "epoch": 0.5}
    assert (run_dir / "run.json").read_bytes() == run_bytes
    assert tree(prepared["attempt_dir"]) == original_attempt
    assert (
        read_json(Path(result["attempt_dir"]) / "attempt.json")["environment"]
        == inputs["environment"]
    )
    before = tree(saved)
    with pytest.raises(metadata.MetadataError):
        metadata.write_checkpoint_manifest(run_dir, saved)
    assert tree(saved) == before


@pytest.mark.parametrize("section", ["config", "data", "code"])
def test_resume_rejects_identity_drift_before_writing(prepared, inputs, examples, section):
    saved = checkpoint(prepared)
    metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    before = tree(prepared["run_dir"])
    inputs[section]["changed"] = "different identity"
    with pytest.raises(metadata.MetadataError, match="binding changed"):
        resume(prepared, inputs, examples, saved)
    assert tree(prepared["run_dir"]) == before


@pytest.mark.parametrize(
    "change",
    ["missing", "empty", "tampered", "extra", "foreign", "partial", "bad_step", "missing_template"],
)
def test_incomplete_tampered_or_foreign_checkpoint_never_adds_attempt(
    prepared, inputs, examples, change
):
    saved = checkpoint(prepared)
    run_dir = Path(prepared["run_dir"])
    if change not in {"missing", "empty", "bad_step", "missing_template"}:
        manifest_path = metadata.write_checkpoint_manifest(run_dir, saved)
    if change == "missing":
        (saved / "optimizer.pt").unlink()
    elif change == "empty":
        (saved / "optimizer.pt").write_bytes(b"")
    elif change == "tampered":
        (saved / "optimizer.pt").write_bytes(b"different state")
    elif change == "extra":
        (saved / "unexpected.bin").write_bytes(b"different state")
    elif change in {"foreign", "partial"}:
        manifest = read_json(manifest_path)
        manifest["run_id" if change == "foreign" else "status"] = (
            "foreign" if change == "foreign" else "partial"
        )
        write_json(manifest_path, manifest)
    elif change == "bad_step":
        write_json(saved / "trainer_state.json", {"global_step": -1, "epoch": 0.5})
    elif change == "missing_template":
        write_json(saved / "tokenizer_config.json", {})
    before = tree(run_dir)
    with pytest.raises((metadata.MetadataError, OSError)):
        if change in {"missing", "empty", "bad_step", "missing_template"}:
            metadata.write_checkpoint_manifest(run_dir, saved)
        else:
            resume(prepared, inputs, examples, saved)
    assert tree(run_dir) == before
    assert len(list((run_dir / "attempts").iterdir())) == 1


def test_missing_checkpoint_never_falls_back_to_new_run(prepared, inputs, examples):
    before = tree(Path(prepared["run_dir"]).parent)
    with pytest.raises(metadata.MetadataError):
        resume(prepared, inputs, examples, Path(prepared["run_dir"]) / "absent")
    assert tree(Path(prepared["run_dir"]).parent) == before


def test_foreign_checkpoint_path_rejected_even_with_same_configuration(
    tmp_path, prepared, inputs, examples
):
    other = metadata.create_attempt(tmp_path / "runs", inputs, examples)
    saved = checkpoint(other)
    metadata.write_checkpoint_manifest(Path(other["run_dir"]), saved)
    before = tree(tmp_path / "runs")
    with pytest.raises(metadata.MetadataError):
        resume(prepared, inputs, examples, saved)
    assert tree(tmp_path / "runs") == before


def symlink_or_skip(path, target, *, directory=False):
    try:
        path.symlink_to(target, target_is_directory=directory)
    except OSError:
        pytest.skip("Symlink privilege unavailable on this host")


def test_symlink_output_and_checkpoint_files_are_refused(tmp_path, prepared, inputs, examples):
    outside = tmp_path / "outside"
    outside.mkdir()
    alias = tmp_path / "alias"
    symlink_or_skip(alias, outside, directory=True)
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(alias, inputs, examples)
    assert list(outside.iterdir()) == []
    saved = checkpoint(prepared)
    optimizer = saved / "optimizer.pt"
    optimizer.unlink()
    external = outside / "optimizer.pt"
    external.write_bytes(b"do not read or overwrite")
    symlink_or_skip(optimizer, external)
    with pytest.raises(metadata.MetadataError):
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    assert external.read_bytes() == b"do not read or overwrite"


def test_hardlinked_checkpoint_file_is_not_owned(prepared, tmp_path):
    saved = checkpoint(prepared)
    external = tmp_path / "external.pt"
    external.write_bytes(b"shared user file")
    (saved / "optimizer.pt").unlink()
    try:
        os.link(external, saved / "optimizer.pt")
    except OSError:
        pytest.skip("Hardlinks unavailable")
    with pytest.raises(metadata.MetadataError):
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    assert external.read_bytes() == b"shared user file"


class Parameter:
    def __init__(self, count, trainable):
        self.count = count
        self.requires_grad = trainable

    def numel(self):
        return self.count


class LoadedAdapter:
    """A tensor-free protocol model whose independently known counts are 16/116."""

    def __init__(self):
        self.parameters = [
            ("base_model.model.layer.weight", Parameter(100, False)),
            ("base_model.model.q_proj.lora_A.default.weight", Parameter(4, True)),
            ("base_model.model.q_proj.lora_B.default.weight", Parameter(4, True)),
            ("base_model.model.v_proj.lora_A.default.weight", Parameter(4, True)),
            ("base_model.model.v_proj.lora_B.default.weight", Parameter(4, True)),
        ]
        self.reported = (16, 116)

    def named_parameters(self):
        return iter(self.parameters)

    def get_nb_trainable_parameters(self):
        return self.reported


def test_actual_observation_counts_trainables_and_preserves_unrelated_attempt_fields(prepared):
    attempt_path = Path(prepared["attempt_dir"]) / "attempt.json"
    before = read_json(attempt_path)
    result = metadata.record_model_metadata(Path(prepared["attempt_dir"]), LoadedAdapter())
    after = read_json(attempt_path)
    assert result["trainable_parameters"] == 16
    assert result["total_parameters"] == 116
    assert result["trainable_ratio"] == 16 / 116
    assert len(result["trainable_names"]) == 4
    assert result["base_frozen"] is True
    assert result["gpu_smoke"]["status"] == "not_verified"
    assert {key: value for key, value in after.items() if key != "runtime_model"} == {
        key: value for key, value in before.items() if key != "runtime_model"
    }
    assert after["status"] == "prepared"
    before_second = attempt_path.read_bytes()
    with pytest.raises(metadata.MetadataError):
        metadata.record_model_metadata(Path(prepared["attempt_dir"]), LoadedAdapter())
    assert attempt_path.read_bytes() == before_second


@pytest.mark.parametrize(
    "change",
    [
        "all_frozen",
        "base_trainable",
        "wrong_target",
        "unpaired",
        "count_mismatch",
        "duplicate",
        "no_protocol",
    ],
)
def test_invalid_model_observations_never_claim_frozen_base_or_update_metadata(prepared, change):
    model = LoadedAdapter()
    if change == "all_frozen":
        for _, parameter in model.parameters:
            parameter.requires_grad = False
    elif change == "base_trainable":
        model.parameters[0][1].requires_grad = True
    elif change == "wrong_target":
        model.parameters[1] = ("base_model.model.other.lora_A.default.weight", Parameter(4, True))
    elif change == "unpaired":
        model.parameters.pop()
    elif change == "count_mismatch":
        model.parameters[1][1].count = 5
    elif change == "duplicate":
        model.parameters.append(model.parameters[1])
    elif change == "no_protocol":
        model = object()
    before = tree(prepared["run_dir"])
    with pytest.raises(metadata.MetadataError):
        metadata.record_model_metadata(Path(prepared["attempt_dir"]), model)
    assert tree(prepared["run_dir"]) == before


def test_identifier_collision_cannot_overwrite_an_existing_run(
    tmp_path, inputs, examples, monkeypatch
):
    monkeypatch.setattr(metadata, "_identifier", lambda: "20250101T000000000000Z-" + "a" * 32)
    first = metadata.create_attempt(tmp_path / "runs", inputs, examples)
    before = tree(tmp_path / "runs")
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(tmp_path / "runs", inputs, examples)
    assert tree(tmp_path / "runs") == before
    assert read_json(Path(first["run_dir"]) / "run.json")["run_id"] == first["run_id"]


@pytest.mark.parametrize("change", ["mode", "audit_examples", "run_json"])
def test_resume_refuses_mode_and_immutable_audit_tampering(prepared, inputs, examples, change):
    saved = checkpoint(prepared)
    run_dir = Path(prepared["run_dir"])
    metadata.write_checkpoint_manifest(run_dir, saved)
    if change == "audit_examples":
        (run_dir / "mask_examples.json").write_text("[]")
    elif change == "run_json":
        run = read_json(run_dir / "run.json")
        run["config"]["schedule"]["total_optimizer_updates"] += 1
        write_json(run_dir / "run.json", run)
    before = tree(run_dir)
    with pytest.raises(metadata.MetadataError):
        metadata.create_attempt(
            run_dir.parent,
            inputs,
            examples,
            run_dir=run_dir,
            resume_from=saved,
            inspection=change == "mode",
        )
    assert tree(run_dir) == before


@pytest.mark.parametrize("change", ["template", "rank", "model", "revision", "extra_adapter"])
def test_inventory_refuses_foreign_checkpoint_contents_before_binding(prepared, change):
    saved = checkpoint(prepared)
    if change == "template":
        write_json(saved / "tokenizer_config.json", {"chat_template": "{{ different }}"})
    else:
        adapter = read_json(saved / "adapter_config.json")
        key, value = {
            "rank": ("r", 32),
            "model": ("base_model_name_or_path", "Other/model"),
            "revision": ("revision", "b" * 40),
            "extra_adapter": ("modules_to_save", ["lm_head"]),
        }[change]
        adapter[key] = value
        write_json(saved / "adapter_config.json", adapter)
    before = tree(saved)
    with pytest.raises(metadata.MetadataError):
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    assert tree(saved) == before
    assert not (saved / "checkpoint_manifest.json").exists()


def test_checkpoint_changes_during_inventory_cannot_receive_complete_marker(prepared, monkeypatch):
    saved = checkpoint(prepared)
    original_hash = metadata._hash_file
    changed = False

    def mutate_after_hash(path):
        nonlocal changed
        result = original_hash(path)
        if path == saved / "optimizer.pt" and not changed:
            changed = True
            path.write_bytes(b"changed after first inventory")
        return result

    monkeypatch.setattr(metadata, "_hash_file", mutate_after_hash)
    with pytest.raises(metadata.MetadataError):
        metadata.write_checkpoint_manifest(Path(prepared["run_dir"]), saved)
    assert not (saved / "checkpoint_manifest.json").exists()
    assert not (Path(prepared["run_dir"]) / ".metadata.lock").exists()


def test_model_observation_uses_peft_logical_count_for_packed_four_bit_base(prepared):
    class Params4bit(Parameter):
        def element_size(self):
            return 1

    model = LoadedAdapter()
    model.parameters[0] = ("base_model.model.layer.weight", Params4bit(50, False))
    observation = metadata.record_model_metadata(Path(prepared["attempt_dir"]), model)
    assert observation["total_parameters"] == 116
    assert observation["trainable_parameters"] == 16
