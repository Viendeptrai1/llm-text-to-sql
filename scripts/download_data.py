"""Download the Vietnamese question files and the original SQLite databases.

ViSpider / ViBIRD on Hugging Face only ship questions + gold SQL. To *execute*
SQL we also need the databases from the original Spider and BIRD releases.

    uv run python scripts/download_data.py                # everything for dev
    uv run python scripts/download_data.py --only vibird bird
    uv run python scripts/download_data.py --bird-train   # +BIRD train DBs (very large)

Resulting layout (all under data/, which is gitignored):

    data/vispider/vispider_{train,dev,test}.json, tables.json, test_tables.json
    data/vibird/vibird_{train,dev}.json
    data/spider/database/<db_id>/<db_id>.sqlite        (train + dev)
    data/spider/test_database/<db_id>/<db_id>.sqlite   (test)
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

# Official sources, as linked from yale-lily.github.io/spider and bird-bench.github.io
SPIDER_GDRIVE_ID = "1403EGqzIDoHMdQF4c9Bkyl7dZLZ5Wt6J"
BIRD_DEV_URL = "https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip"
BIRD_TRAIN_URL = "https://bird-bench.oss-cn-beijing.aliyuncs.com/train.zip"

VISPIDER_FILES = [
    "vispider_train.json",
    "vispider_dev.json",
    "vispider_test.json",
    "tables.json",
    "test_tables.json",
]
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


def download_spider() -> None:
    out = DATA / "spider"
    if (out / "database").is_dir() and (out / "test_database").is_dir():
        print("  have data/spider/{database,test_database}")
        return
    import gdown

    tmp = DATA / "_tmp_spider"
    tmp.mkdir(parents=True, exist_ok=True)
    zip_path = tmp / "spider_data.zip"
    if not zip_path.exists():
        gdown.download(id=SPIDER_GDRIVE_ID, output=str(zip_path), quiet=False)
    extract_members(zip_path, tmp, lambda n: "/database/" in n or "/test_database/" in n)
    out.mkdir(parents=True, exist_ok=True)
    for sub in ("database", "test_database"):
        found = [p for p in tmp.rglob(sub) if p.is_dir()]
        if not found:
            raise RuntimeError(f"{sub}/ not found in spider_data.zip")
        shutil.rmtree(out / sub, ignore_errors=True)
        shutil.move(str(found[0]), out / sub)
    shutil.rmtree(tmp)
    print("  got  data/spider/{database,test_database}")


def download_bird(split: str, url: str) -> None:
    out = DATA / "bird" / f"{split}_databases"
    if out.is_dir():
        print(f"  have {out}")
        return
    tmp = DATA / f"_tmp_bird_{split}"
    tmp.mkdir(parents=True, exist_ok=True)
    outer = tmp / f"{split}.zip"
    if not outer.exists():
        http_download(url, outer)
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
    steps = ["vispider", "vibird", "spider", "bird"]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="+", choices=steps, default=steps)
    ap.add_argument(
        "--bird-train",
        action="store_true",
        help="also download BIRD train databases (tens of GB unpacked)",
    )
    args = ap.parse_args()

    if "vispider" in args.only:
        print("ViSpider questions (Hugging Face)")
        download_hf("hoadm/vispider", VISPIDER_FILES, DATA / "vispider")
    if "vibird" in args.only:
        print("ViBIRD questions (Hugging Face)")
        download_hf("hoadm/vibird", VIBIRD_FILES, DATA / "vibird")
    if "spider" in args.only:
        print("Spider databases (Google Drive)")
        download_spider()
    if "bird" in args.only:
        print("BIRD dev databases")
        download_bird("dev", BIRD_DEV_URL)
        if args.bird_train:
            print("BIRD train databases")
            download_bird("train", BIRD_TRAIN_URL)


if __name__ == "__main__":
    main()
