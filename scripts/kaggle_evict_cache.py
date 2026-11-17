"""Drop the page cache of big files on a Kaggle host, every few seconds.

    python scripts/kaggle_evict_cache.py /root/vits-data /root/.cache/huggingface ...

Kaggle sessions were cancelled (CANCEL_ACKNOWLEDGED) right when the container's
memory, almost all of it page cache from copying databases, installing vLLM or
reading model weights, approached the 30 GB cgroup limit. The kernel would
reclaim that cache, but whatever watches the session seems to count it. This
loop (every second) asks the kernel to drop cached pages of files under the given folders
(posix_fadvise DONTNEED needs no privileges; pages that are mapped or dirty
are kept, so running programs are unaffected).
"""

from __future__ import annotations

import os
import sys
import time

MIN_SIZE = 1 << 20  # only files of 1 MB or more


def evict(roots: list[str]) -> None:
    os.sync()  # dirty pages cannot be dropped; write them out first
    for root in roots:
        for folder, _, files in os.walk(root):
            for name in files:
                path = os.path.join(folder, name)
                try:
                    if os.path.getsize(path) < MIN_SIZE:
                        continue
                    fd = os.open(path, os.O_RDONLY)
                except OSError:
                    continue
                try:
                    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                finally:
                    os.close(fd)


def cgroup_mb(key: str) -> int:
    if key == "current":
        with open("/sys/fs/cgroup/memory.current") as f:
            return int(f.read()) >> 20
    with open("/sys/fs/cgroup/memory.stat") as f:
        for line in f:
            k, v = line.split()
            if k == key:
                return int(v) >> 20
    return -1


if __name__ == "__main__":
    roots = sys.argv[1:]
    last = 0.0
    while True:
        evict(roots)
        if time.time() - last >= 10:
            last = time.time()
            print(
                time.strftime("%T"),
                f"cgroup={cgroup_mb('current')}M anon={cgroup_mb('anon')}M "
                f"file={cgroup_mb('file')}M",
                flush=True,
            )
        time.sleep(1)
