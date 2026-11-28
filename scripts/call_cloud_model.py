"""Call one localhost model every ten seconds until explicitly stopped.

Requests are sequential per worker. Slow calls never overlap or accumulate;
endpoint outages are logged and retried without ending the worker.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--profile", choices=("base", "sft"), required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    entry = config["profiles"][args.profile]
    url = f"http://127.0.0.1:{entry['port']}/v1/chat/completions"
    payload = json.dumps(
        {
            "model": entry["served_name"],
            "messages": [
                {"role": "system", "content": "Return only one SQLite query."},
                {"role": "user", "content": "Viết truy vấn SQLite trả về số 1."},
            ],
            "temperature": 0,
            "max_tokens": 16,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    interval_s = 10
    sequence = 0
    while True:
        started = time.monotonic()
        sequence += 1
        event = {
            "utc": datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — SSH uses Python 3.10
            "profile": args.profile,
            "model": entry["served_name"],
            "sequence": sequence,
            "interval_s": interval_s,
        }
        try:
            request = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
            if result["model"] != entry["served_name"]:
                raise ValueError("Endpoint returned a different model identity.")
            event.update(
                status="ok",
                usage=result["usage"],
                finish_reason=result["choices"][0]["finish_reason"],
            )
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as exc:
            event.update(status="error", error=f"{type(exc).__name__}: {exc}")
        elapsed = time.monotonic() - started
        event["seconds"] = round(elapsed, 3)
        print(json.dumps(event, ensure_ascii=False), flush=True)
        time.sleep(max(0, interval_s - elapsed))


if __name__ == "__main__":
    main()
