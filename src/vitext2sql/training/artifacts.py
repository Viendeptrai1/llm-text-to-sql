"""Attempt logs and verified, resumable PEFT training checkpoints.

Run identity and checkpoint bindings belong to training.metadata. This module adds
training state, external backups and retention without weakening those checks.
"""

from __future__ import annotations

import contextlib
import json
import math
import numbers
import os
import random
import shutil
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from . import metadata


def _timestamp():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _finite_json(value, path="", invalid=None):
    """Keep JSON standards-compliant without concealing non-finite metrics."""
    if invalid is None:
        invalid = []
    if isinstance(value, BaseException):
        return type(value).__name__
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            key = str(key)
            lowered = key.lower()
            if any(
                secret in lowered
                for secret in ("password", "credential", "api_key", "access_token", "authorization")
            ):
                result[key] = "[redacted]"
            elif lowered in {"error", "exception", "error_message", "traceback"}:
                result[key] = (
                    type(item).__name__ if isinstance(item, BaseException) else "[redacted]"
                )
            else:
                result[key] = _finite_json(item, f"{path}.{key}".lstrip("."), invalid)
        return result
    if isinstance(value, (list, tuple)):
        return [_finite_json(item, f"{path}[{index}]", invalid) for index, item in enumerate(value)]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, numbers.Real):
        value = float(value)
        if not math.isfinite(value):
            invalid.append(path)
            return None
        return value
    if isinstance(value, Path):
        return str(value)
    raise TypeError("Training logs require JSON-compatible values")


def _append(path, record):
    invalid = []
    safe = _finite_json(record, invalid=invalid)
    if invalid:
        safe["nonfinite_fields"] = invalid
    payload = json.dumps(safe, ensure_ascii=False, allow_nan=False, sort_keys=True) + "\n"
    with Path(path).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return safe


def _capture_rng():
    import numpy as np
    import torch

    numpy_state = np.random.get_state()
    return {
        "python": random.getstate(),
        "numpy": {
            "algorithm": numpy_state[0],
            "keys": torch.tensor(numpy_state[1].astype("int64")),
            "position": int(numpy_state[2]),
            "has_gauss": int(numpy_state[3]),
            "cached_gaussian": float(numpy_state[4]),
        },
        "torch": torch.get_rng_state(),
        "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_initialized() else [],
    }


def _restore_rng(state):
    import numpy as np
    import torch

    numpy_state = state["numpy"]
    if state["cuda"] and (
        not torch.cuda.is_available() or len(state["cuda"]) != torch.cuda.device_count()
    ):
        raise metadata.MetadataError("Checkpoint CUDA RNG topology differs from this process")
    random.setstate(state["python"])
    np.random.set_state(
        (
            numpy_state["algorithm"],
            numpy_state["keys"].numpy().astype("uint32"),
            numpy_state["position"],
            numpy_state["has_gauss"],
            numpy_state["cached_gaussian"],
        )
    )
    torch.set_rng_state(state["torch"])
    if state["cuda"]:
        torch.cuda.set_rng_state_all(state["cuda"])


class TrainingArtifacts:
    """One attempt's durable logs and the owning run's checkpoint lifecycle."""

    def __init__(
        self,
        run_dir: Path,
        attempt_dir: Path,
        backup_root: Path,
        tokenizer,
        config: dict,
        *,
        sync_callback=None,
    ):
        from torch.utils.tensorboard import SummaryWriter

        self.run_dir = metadata._safe_path(run_dir)
        self.attempt_dir = metadata._safe_path(attempt_dir)
        self._run = metadata._load_run(self.run_dir)
        if self.attempt_dir.parent != self.run_dir / "attempts":
            raise metadata.MetadataError("Attempt must belong to this run")
        attempt = metadata._read_json(self.attempt_dir / "attempt.json")
        if (
            attempt.get("run_id") != self._run["run_id"]
            or attempt.get("attempt_id") != self.attempt_dir.name
        ):
            raise metadata.MetadataError("Attempt identity differs from its run")
        if attempt.get("fingerprint") != self._run["fingerprint"]:
            raise metadata.MetadataError("Attempt binding differs from its run")
        if metadata.canonical_digest(config) != metadata.canonical_digest(self._run["config"]):
            raise metadata.MetadataError("Runtime config differs from the immutable run")
        self.config = config
        if sync_callback is not None and not callable(sync_callback):
            raise TypeError("sync_callback must be callable")
        self._sync_callback = sync_callback
        self.tokenizer = tokenizer
        self.run_id = self._run["run_id"]
        self.attempt_id = attempt["attempt_id"]
        self._backup = metadata._safe_path(backup_root) / self.run_id / "checkpoints"
        if self._backup.is_relative_to(self.run_dir) or self.run_dir.is_relative_to(self._backup):
            raise metadata.MetadataError("Checkpoint backup must be outside the training run")
        self._checkpoints = self.run_dir / "checkpoints"
        self._inventory_dir = self.run_dir / "inventory"
        for directory in (self._checkpoints, self._inventory_dir, self._backup):
            directory.mkdir(parents=True, exist_ok=True)
            metadata._directory(metadata._safe_path(directory))
        self._journal = self._inventory_dir / "checkpoints.jsonl"
        self._closed = False
        self._gpu_snapshot = None
        self._gpu_snapshot_time = -math.inf
        self._writer = SummaryWriter(log_dir=str(self.attempt_dir / "tensorboard"))
        try:
            self.event("attempt_opened")
            self._backup_metadata()
        except BaseException:
            self._writer.close()
            self._closed = True
            raise

    def _record(self, fields):
        return {**fields, "utc": _timestamp(), "run_id": self.run_id, "attempt_id": self.attempt_id}

    def event(self, name: str, **fields):
        if self._closed:
            raise RuntimeError("Training artifacts are closed")
        return _append(self.attempt_dir / "events.jsonl", self._record({**fields, "event": name}))

    @contextlib.contextmanager
    def phase(self, name: str):
        start = time.perf_counter()
        self.event("phase_started", phase=name)
        try:
            yield
        except BaseException as exc:
            self.event(
                "phase_finished",
                phase=name,
                status="failed",
                error_type=type(exc).__name__,
                duration_s=time.perf_counter() - start,
            )
            raise
        else:
            self.event(
                "phase_finished",
                phase=name,
                status="complete",
                duration_s=time.perf_counter() - start,
            )
        finally:
            self._backup_metadata()

    def _scalars(self, prefix, record, step):
        for key, value in record.items():
            if isinstance(value, dict):
                self._scalars(f"{prefix}/{key}", value, step)
            elif (
                isinstance(value, numbers.Real)
                and not isinstance(value, bool)
                and math.isfinite(float(value))
            ):
                self._writer.add_scalar(f"{prefix}/{key}", float(value), step)

    def log_step(self, record: dict):
        if self._closed:
            raise RuntimeError("Training artifacts are closed")
        safe = _append(self.attempt_dir / "steps.jsonl", self._record(record))
        step = int(record["global_step"])
        logging = self.config.get("logging", {})
        frequency = int(logging.get("tensorboard_steps", 10))
        if (step == 1 and logging.get("logging_first_step", True)) or (
            frequency > 0 and step % frequency == 0
        ):
            self._scalars("train", safe, step)
            self._backup_metadata()

    def log_eval(self, record: dict):
        if self._closed:
            raise RuntimeError("Training artifacts are closed")
        safe = _append(self.attempt_dir / "eval_loss.jsonl", self._record(record))
        self._scalars("eval", safe, int(record.get("global_step", 0)))
        self._backup_metadata()

    def _backup_metadata(self, *, sync=True):
        """Preserve run identity and raw logs, not only weights that cannot stand alone."""
        self._writer.flush()
        backup_run = self._backup.parent
        sources = [self.run_dir / "run.json", self.run_dir / "mask_examples.json"]
        evaluation_dir = self.run_dir / "evaluation"
        if evaluation_dir.exists():
            sources.extend(
                path
                for path in evaluation_dir.rglob("*")
                if path.is_file() and not path.name.startswith(".") and path.suffix != ".tmp"
            )
        sources.extend(
            path
            for path in (self.run_dir / "attempts").rglob("*")
            if path.is_file() and not path.name.startswith(".")
        )
        if self._journal.exists():
            sources.append(self._journal)
        for source in sources:
            relative = source.relative_to(self.run_dir)
            destination = metadata._safe_path(backup_run / relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
            expected = metadata._hash_file(source)
            if destination.exists() and metadata._hash_file(destination) == expected:
                continue
            if destination.exists() and relative.as_posix() in {"run.json", "mask_examples.json"}:
                raise metadata.MetadataError("External backup belongs to different run metadata")
            descriptor, name = tempfile.mkstemp(prefix=".metadata-", dir=destination.parent)
            temporary = Path(name)
            try:
                with os.fdopen(descriptor, "wb") as target, source.open("rb") as original:
                    shutil.copyfileobj(original, target)
                    target.flush()
                    os.fsync(target.fileno())
                if (
                    metadata._hash_file(temporary) != expected
                    or metadata._hash_file(source) != expected
                ):
                    raise metadata.MetadataError("Run log changed while backing up")
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)
        if sync and self._sync_callback is not None:
            self._sync_callback()

    def resources(self):
        """Observe memory/disk and cached read-only driver data; never initialize CUDA."""
        import torch

        result = {"disk_free_bytes": shutil.disk_usage(self.run_dir).free}
        try:
            import psutil

            process = psutil.Process()
            result.update(
                cpu_rss_bytes=process.memory_info().rss,
                cpu_ram_available_bytes=psutil.virtual_memory().available,
            )
        except ImportError:
            result.update(
                cpu_rss_bytes=None,
                cpu_ram_available_bytes=None,
                cpu_ram_reason="psutil_not_installed",
            )
        except OSError as exc:
            result.update(cpu_rss_bytes=None, cpu_ram_reason=type(exc).__name__)
        if torch.cuda.is_initialized():
            result.update(
                gpu_allocated_bytes=torch.cuda.memory_allocated(),
                gpu_reserved_bytes=torch.cuda.memory_reserved(),
                gpu_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                gpu_peak_reserved_bytes=torch.cuda.max_memory_reserved(),
            )
        else:
            result.update(
                gpu_allocated_bytes=None,
                gpu_reserved_bytes=None,
                gpu_peak_allocated_bytes=None,
                gpu_peak_reserved_bytes=None,
                gpu_reason="cuda_not_initialized",
            )
        now = time.monotonic()
        if now - self._gpu_snapshot_time >= 10:
            self._gpu_snapshot_time = now
            executable = shutil.which("nvidia-smi")
            if executable is None:
                self._gpu_snapshot = {"gpus": None, "gpu_driver_reason": "nvidia_smi_unavailable"}
            else:
                try:
                    output = subprocess.run(
                        [
                            executable,
                            "--query-gpu=index,memory.used,memory.total,utilization.gpu,power.draw",
                            "--format=csv,noheader,nounits",
                        ],
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=True,
                    )
                    fields = (
                        "index",
                        "memory_used_mib",
                        "memory_total_mib",
                        "utilization_percent",
                        "power_watts",
                    )
                    gpus = []
                    for line in output.stdout.splitlines():
                        values = line.split(",")
                        if len(values) != len(fields):
                            raise ValueError("Unexpected GPU snapshot columns")
                        gpus.append(
                            {
                                key: float(value.strip())
                                if value.strip().replace(".", "", 1).isdigit()
                                else None
                                for key, value in zip(fields, values, strict=True)
                            }
                        )
                    self._gpu_snapshot = {"gpus": gpus}
                except (OSError, subprocess.SubprocessError, ValueError) as exc:
                    self._gpu_snapshot = {"gpus": None, "gpu_driver_reason": type(exc).__name__}
        result.update(self._gpu_snapshot)
        return result

    def _verify(self, checkpoint):
        checkpoint = metadata._safe_path(checkpoint)
        run = metadata._load_run(self.run_dir)
        if run != self._run:
            raise metadata.MetadataError("Run binding changed during training")
        verified = metadata._verify_checkpoint(self.run_dir, checkpoint, run)
        return checkpoint, verified

    def _backup_verified(self, checkpoint, verified):
        destination = self._backup / checkpoint.name
        expected = metadata._inventory(checkpoint)

        def compare(path):
            metadata._directory(metadata._safe_path(path))
            if (
                metadata._inventory(path) != expected
                or metadata._hash_file(path / "checkpoint_manifest.json")
                != verified["checkpoint_manifest_sha256"]
            ):
                raise metadata.MetadataError("External checkpoint backup verification failed")

        if destination.exists() or destination.is_symlink():
            compare(destination)
            return destination
        staging = Path(tempfile.mkdtemp(prefix=".backup-", dir=self._backup))
        try:
            shutil.copytree(checkpoint, staging, dirs_exist_ok=True)
            compare(staging)
            self._sync_files(staging)
            metadata._publish_directory(staging, destination)
            compare(destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
        return destination

    @staticmethod
    def _sync_files(directory):
        for path in directory.rglob("*"):
            if path.is_file():
                with path.open("r+b") as stream:
                    os.fsync(stream.fileno())

    def _entries(self):
        if not self._journal.exists():
            return {}
        metadata._file_info(self._journal)
        entries = {}
        with self._journal.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    name = row["checkpoint"]
                    if (
                        not isinstance(name, str)
                        or Path(name).name != name
                        or not name.startswith("checkpoint-")
                        or row["run_id"] != self.run_id
                    ):
                        raise ValueError
                except (ValueError, KeyError, TypeError) as exc:
                    raise metadata.MetadataError("Invalid checkpoint lifecycle inventory") from exc
                entries[name] = row
        return entries

    def _retention(self):
        entries = self._entries()
        active = [row for row in entries.values() if row.get("status") == "complete"]
        active.sort(key=lambda row: row["global_step"], reverse=True)
        keep = {row["checkpoint"] for row in active[:2]}
        keep.update(row["checkpoint"] for row in active if row.get("epoch_pinned"))
        for row in active:
            if row["checkpoint"] in keep:
                continue
            path = self._checkpoints / row["checkpoint"]
            if not path.exists():
                continue
            _, verified = self._verify(path)
            if verified["checkpoint_manifest_sha256"] != row["checkpoint_manifest_sha256"]:
                raise metadata.MetadataError("Retention refused a changed checkpoint")
            with self.phase("backup"):
                self._backup_verified(path, verified)
            shutil.rmtree(path)
            _append(
                self._journal,
                self._record({**row, "status": "deleted", "deleted_at": _timestamp()}),
            )

    def save_checkpoint(self, model, optimizer, scheduler, state: dict, *, epoch_end=False) -> Path:
        import torch

        # Refuse non-finite or non-JSON trainer state rather than silently changing it.
        metadata.canonical_digest(state)
        step = state.get("global_step")
        if not isinstance(step, int) or isinstance(step, bool) or step < 0:
            raise metadata.MetadataError("Checkpoint requires a nonnegative global_step")
        destination = self._checkpoints / f"checkpoint-{step}"
        with metadata._lock(self._inventory_dir):
            if destination.exists() or destination.is_symlink():
                _, verified = self._verify(destination)
                if metadata._read_json(destination / "trainer_state.json") != state:
                    raise metadata.MetadataError(
                        "Same-step checkpoint has a different trainer state; refusing overwrite"
                    )
            else:
                staging = Path(tempfile.mkdtemp(prefix=".checkpoint-", dir=self._checkpoints))
                try:
                    model.save_pretrained(staging, safe_serialization=True)
                    self.tokenizer.save_pretrained(staging)
                    torch.save(optimizer.state_dict(), staging / "optimizer.pt")
                    torch.save(scheduler.state_dict(), staging / "scheduler.pt")
                    torch.save(_capture_rng(), staging / "rng_state.pth")
                    metadata._write_exclusive(staging / "trainer_state.json", state)
                    metadata.write_checkpoint_manifest(self.run_dir, staging)
                    self._sync_files(staging)
                    metadata._publish_directory(staging, destination)
                finally:
                    if staging.exists():
                        shutil.rmtree(staging)
                _, verified = self._verify(destination)
            with self.phase("backup"):
                backup = self._backup_verified(destination, verified)
            previous = self._entries().get(destination.name, {})
            row = {
                "checkpoint": destination.name,
                "global_step": step,
                "state": state,
                "status": "complete",
                "epoch_pinned": bool(epoch_end or previous.get("epoch_pinned")),
                "backup": str(backup),
                "backup_verified": True,
                **verified,
            }
            row["status"] = "complete"
            _append(self._journal, self._record(row))
            self.event(
                "checkpoint_saved",
                checkpoint=destination.name,
                global_step=step,
                epoch_pinned=row["epoch_pinned"],
                backup_verified=True,
                inventory_sha256=verified["inventory_sha256"],
            )
            try:
                self._backup_metadata()
            except BaseException:
                _append(
                    self._journal,
                    self._record({**row, "status": "persistence_failed"}),
                )
                # Keep both inventories honest for the caller's final volume flush.
                self._backup_metadata(sync=False)
                raise
            self._retention()
            self._backup_metadata()
        return destination

    @staticmethod
    def _load_adapter_bytes(checkpoint, model):
        from peft import get_peft_model_state_dict, set_peft_model_state_dict
        from safetensors.torch import load_file

        adapters = getattr(model, "peft_config", {})
        if set(adapters) != {"default"}:
            raise metadata.MetadataError(
                "Checkpoint reload requires exactly the default LoRA adapter"
            )
        weights = load_file(str(checkpoint / "adapter_model.safetensors"), device="cpu")
        expected = get_peft_model_state_dict(model, adapter_name="default")
        if set(weights) != set(expected) or any(
            weights[key].shape != expected[key].shape for key in expected
        ):
            raise metadata.MetadataError("Checkpoint adapter tensors differ from the loaded model")
        set_peft_model_state_dict(model, weights, adapter_name="default")

    def reload_adapter(self, checkpoint: Path, model):
        checkpoint, _ = self._verify(checkpoint)
        self._load_adapter_bytes(checkpoint, model)
        self.event("adapter_reloaded", checkpoint=checkpoint.name)

    def load_checkpoint(self, checkpoint: Path, model, optimizer, scheduler) -> dict:
        import torch

        started = time.perf_counter()

        # Inventory validation must precede ALL deserialization, even weights_only.
        checkpoint, verified = self._verify(checkpoint)
        state = metadata._read_json(checkpoint / "trainer_state.json")
        optimizer_state = torch.load(
            checkpoint / "optimizer.pt", map_location="cpu", weights_only=True
        )
        scheduler_state = torch.load(
            checkpoint / "scheduler.pt", map_location="cpu", weights_only=True
        )
        rng_state = torch.load(checkpoint / "rng_state.pth", map_location="cpu", weights_only=True)
        self._load_adapter_bytes(checkpoint, model)
        optimizer.load_state_dict(optimizer_state)
        scheduler.load_state_dict(scheduler_state)
        # Nothing consuming model RNG may follow restoration in this method.
        _restore_rng(rng_state)
        self.event(
            "checkpoint_restored",
            checkpoint=checkpoint.name,
            global_step=state["global_step"],
            inventory_sha256=verified["inventory_sha256"],
            duration_s=time.perf_counter() - started,
        )
        return state

    def close(self):
        if not self._closed:
            try:
                self.event("attempt_closed")
                from .reporting import export_attempt_metrics

                try:
                    export_attempt_metrics(self.attempt_dir)
                finally:
                    # Raw logs must still reach the backup if a derived report fails.
                    self._backup_metadata()
            finally:
                self._writer.close()
                self._closed = True
