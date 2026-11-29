"""Download the Vietnamese question files and the original SQLite databases.

ViBIRD on Hugging Face only ships questions and gold SQL. To execute SQL we
also need the databases from the original BIRD releases.

    uv run python scripts/download_data.py                # everything for dev
    uv run python scripts/download_data.py --only vibird bird
    uv run python scripts/download_data.py --bird-train   # +BIRD train DBs (very large)

Resulting layout (all under data/, which is gitignored):

    data/vibird/vibird_{train,dev}.json
    data/bird/dev_databases/<db_id>/<db_id>.sqlite
    data/bird/train_databases/<db_id>/<db_id>.sqlite   (only with --bird-train)
"""

from __future__ import annotations

import argparse
import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("VITS_DATA_DIR") or ROOT / "data")  # same override as data.py

# Official sources, as linked from bird-bench.github.io
BIRD_DEV_URL = "https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip"
BIRD_TRAIN_URL = "https://bird-bench.oss-cn-beijing.aliyuncs.com/train.zip"

VIBIRD_FILES = ["vibird_train.json", "vibird_dev.json"]


def download_hf(repo_id: str, files: list[str], dest: Path) -> None:
    from huggingface_hub import hf_hub_download

    dest.mkdir(parents=True, exist_ok=True)
    for name in files:
        if (dest / name).exists():
            print(f"  have {dest / name}")
            continue
        hf_hub_download(repo_id, name, repo_type="dataset", local_dir=dest)
        print(f"  got  {dest / name}")
    shutil.rmtree(dest / ".cache", ignore_errors=True)


def http_download(url: str, dest: Path) -> None:
    """Streamed download with resume, so a dropped connection is not fatal."""
    import requests
    from tqdm import tqdm

    part = dest.with_suffix(dest.suffix + ".part")
    done = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={done}-"} if done else {}
    with requests.get(url, stream=True, headers=headers, timeout=60) as r:
        if r.status_code == 416:  # already complete
            part.rename(dest)
            return
        r.raise_for_status()
        if r.status_code != 206:  # server ignored the Range header
            done = 0
        total = done + int(r.headers.get("Content-Length", 0))
        with (
            open(part, "ab" if done else "wb") as f,
            tqdm(total=total, initial=done, unit="B", unit_scale=True, desc=dest.name) as bar,
        ):
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
                bar.update(len(chunk))
    part.rename(dest)


def extract_members(zip_path: Path, dest: Path, keep) -> None:
    """Extract only members for which keep(name) is true, skipping macOS junk."""
    dest_root = dest.resolve()
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            name = info.filename
            if "__MACOSX" in name or name.endswith(".DS_Store") or not keep(name):
                continue
            target = (dest / name).resolve()
            if not target.is_relative_to(dest_root):  # zip-slip guard
                raise RuntimeError(f"unsafe path in archive: {name}")
            zf.extract(info, dest)


def download_bird(split: str, url: str) -> None:
    out = DATA / "bird" / f"{split}_databases"
    if out.is_dir():
        print(f"  have {out}")
        if split == "train" and not (DATA / "vibird" / "bird_train_original.json").is_file():
            print("  BIRD train/train.json is missing; see the evidence audit instructions.")
        return
    tmp = DATA / f"_tmp_bird_{split}"
    tmp.mkdir(parents=True, exist_ok=True)
    outer = tmp / f"{split}.zip"
    if not outer.exists():
        http_download(url, outer)
    if split == "train":
        original = DATA / "vibird" / "bird_train_original.json"
        if not original.exists():
            original.parent.mkdir(parents=True, exist_ok=True)
            stage = tmp / "bird_train_original.json"
            with zipfile.ZipFile(outer) as archive, archive.open("train/train.json") as source:
                with stage.open("wb") as target:
                    shutil.copyfileobj(source, target)
            stage.replace(original)
    # The release zip contains a nested <split>_databases.zip
    extract_members(outer, tmp, lambda n: n.endswith(f"{split}_databases.zip"))
    inner = next(tmp.rglob(f"{split}_databases.zip"), None)
    if inner is None:
        raise RuntimeError(f"{split}_databases.zip not found inside {outer.name}")
    outer.unlink()  # free disk before unpacking the inner archive
    extract_members(inner, tmp / "x", lambda n: True)
    found = [p for p in (tmp / "x").rglob(f"{split}_databases") if p.is_dir()]
    if not found:
        raise RuntimeError(f"{split}_databases/ not found after extraction")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(found[0]), out)
    shutil.rmtree(tmp)
    print(f"  got  {out}")


def main() -> None:
    steps = ["vibird", "bird"]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="+", choices=steps, default=steps)
    ap.add_argument(
        "--bird-train",
        action="store_true",
        help="also download BIRD train databases (tens of GB unpacked)",
    )
    args = ap.parse_args()

    if "vibird" in args.only:
        print("ViBIRD questions (Hugging Face)")
        download_hf("hoadm/vibird", VIBIRD_FILES, DATA / "vibird")
    if "bird" in args.only:
        print("BIRD dev databases")
        download_bird("dev", BIRD_DEV_URL)
        if args.bird_train:
            print("BIRD train databases")
            download_bird("train", BIRD_TRAIN_URL)


if __name__ == "__main__":
    main()
