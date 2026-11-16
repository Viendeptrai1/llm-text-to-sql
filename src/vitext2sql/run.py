"""Generate SQL for a dataset split with one model + one method, then score it.

    uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot --limit 50

Writes to outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/:
    run_config.json     the arguments of the run
    predictions.jsonl   one line per example (appended as they finish)
    results.jsonl       per-example correctness
    metrics.json        EX overall and by difficulty / sql_class

Re-running the same command resumes: examples already in predictions.jsonl are skipped.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from tqdm import tqdm

from .data import DATASETS, ROOT, load_examples
from .evaluate import evaluate_file, print_metrics, read_jsonl
from .evaluation import TIMEOUT
from .llm import LLM
from .methods import METHODS, NO_LLM


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dataset", required=True, choices=sorted(DATASETS))
    ap.add_argument("--split", default="dev")
    ap.add_argument("--lang", default="vi", choices=("vi", "en"), help="question language")
    ap.add_argument("--method", default="zero_shot", choices=sorted(METHODS))
    ap.add_argument("--model", help="key in configs/models.yaml (not needed for --method gold)")
    ap.add_argument("--base-url", help="OpenAI-compatible endpoint; default: $LLM_BASE_URL")
    ap.add_argument("--sample-rows", type=int, default=0, help="example rows per table in prompt")
    ap.add_argument("--limit", type=int, help="only the first N examples (smoke tests)")
    ap.add_argument("--workers", type=int, default=16, help="concurrent requests")
    ap.add_argument("--timeout", type=float, default=TIMEOUT, help="seconds per SQL execution")
    ap.add_argument("--tag", help="suffix for the output folder, to keep variants apart")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs")
    args = ap.parse_args()
    if args.method not in NO_LLM and not args.model:
        ap.error(f"--model is required for --method {args.method}")
    return args


def main() -> None:
    args = parse_args()
    examples = load_examples(args.dataset, args.split, args.lang)
    if args.limit:
        examples = examples[: args.limit]

    method_dir = args.method + (f"-{args.tag}" if args.tag else "")
    out_dir = (
        args.out / f"{args.dataset}-{args.split}-{args.lang}" / (args.model or "none") / method_dir
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    config = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    (out_dir / "run_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    pred_path = out_dir / "predictions.jsonl"
    done = {p["id"] for p in read_jsonl(pred_path)} if pred_path.exists() else set()
    todo = [ex for ex in examples if ex.id not in done]
    print(f"{len(examples)} examples, {len(done)} already done, {len(todo)} to run -> {out_dir}")

    if todo:
        method = METHODS[args.method]
        llm = None if args.method in NO_LLM else LLM(args.model, args.base_url)
        failed = 0
        with (
            open(pred_path, "a", encoding="utf-8") as f,
            ThreadPoolExecutor(args.workers) as pool,
        ):
            futures = {pool.submit(method, ex, llm, args): ex for ex in todo}
            for fut in tqdm(as_completed(futures), total=len(futures), desc="predict"):
                ex = futures[fut]
                try:
                    pred = fut.result()
                except Exception as e:  # keep going; the example is retried on resume
                    failed += 1
                    tqdm.write(f"[{ex.id}] {type(e).__name__}: {e}")
                    continue
                row = {"id": ex.id, "db_id": ex.db_id, **pred}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
        if failed:
            print(f"{failed} examples failed and have no prediction; re-run to retry them.")

    print_metrics(evaluate_file(pred_path, args.timeout))


if __name__ == "__main__":
    main()
