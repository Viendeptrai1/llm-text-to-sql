"""Re-extract SQL from the logged raw replies of zero-shot runs, then re-score.

    uv run python scripts/reextract_sql.py outputs/*/*/zero_shot/predictions.jsonl

For fixing extraction bugs without calling any model again: every zero-shot
prediction keeps the model's raw reply (calls[-1].raw), so `sql` can be
recomputed with the current prompts.extract_sql. Changed rows keep the old value
under `sql_before_reextract`; the original file is kept as predictions.jsonl.bak.
Each file is then scored again (results.jsonl, metrics.json).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql.evaluate import evaluate_file  # noqa: E402
from vitext2sql.prompts import extract_sql  # noqa: E402


def main() -> None:
    for arg in sys.argv[1:]:
        path = Path(arg)
        run = json.loads((path.parent / "run_config.json").read_text())
        if run["method"] != "zero_shot":
            print(f"skip {path}: method {run['method']}")
            continue
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]
        changed = 0
        for row in rows:
            new = extract_sql(row["calls"][-1]["raw"])
            if new != row["sql"]:
                row.setdefault("sql_before_reextract", row["sql"])
                row["sql"] = new
                changed += 1
        if changed:
            backup = path.with_suffix(".jsonl.bak")
            if not backup.exists():
                shutil.copy(path, backup)
            path.write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
            )
        before = json.loads((path.parent / "metrics.json").read_text())["ex"]
        after = evaluate_file(path)["ex"] if changed else before
        print(f"{path.parent}: {changed} changed, EX {before} -> {after}", flush=True)


if __name__ == "__main__":
    main()
