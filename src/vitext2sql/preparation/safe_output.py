"""Guard for notebooks that can rebuild frozen data packages.

Notebooks only read by default. Rebuilding needs ``VITS_REBUILD=1`` and first
copies the current output folder to ``data/archives/`` so nothing is lost.
"""

import os
import shutil
from datetime import UTC, datetime
from pathlib import Path


def rebuild_enabled():
    """True only when the caller explicitly asked to rebuild data."""
    return os.environ.get("VITS_REBUILD") == "1"


def archive_before_rebuild(output_dir):
    """Copy ``output_dir`` to ``<data>/archives/<name>-<UTC time>`` and return the copy.

    Copying (not moving) keeps files the rebuild does not regenerate.
    Returns ``None`` when there is nothing to archive yet.
    """
    output_dir = Path(output_dir)
    if not output_dir.is_dir():
        return None
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = output_dir.parent.parent / "archives" / f"{output_dir.name}-{stamp}"
    shutil.copytree(output_dir, target)
    return target
