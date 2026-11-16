# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Research code for an undergraduate thesis (tiểu luận chuyên ngành): **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** — improving LLM Text-to-SQL on Vietnamese questions using execution feedback.

The research plan uses execution feedback in two places: at **inference** (the model repairs its SQL after seeing what happened when it ran) and at **training** (fine-tuning on data built or filtered by execution). The goal is a comparison across several models and several methods to pick the best of each. Only the shared infrastructure and a zero-shot baseline exist so far; README.md has the status table.

The user writes in Vietnamese. README and user-facing docs are Vietnamese; code, identifiers and comments are English.

## Commands

```bash
uv sync                                         # env (dev + data groups)
uv run python scripts/download_data.py          # ~3.1 GB into data/ (gitignored)
uv run pytest                                   # tests need no downloaded data
uv run pytest tests/test_core.py::test_extract_sql
uv run ruff check . && uv run ruff format .

uv run vits-run --dataset vibird --method gold                 # pipeline sanity check, no model
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot --limit 50
uv run vits-eval outputs/<...>/predictions.jsonl               # re-score

MODEL=qwen2.5-coder-7b uv run --group serve modal deploy modal_apps/serve_vllm.py
```

`--method gold` should give 100% on ViSpider dev and ~99.9% on ViBIRD dev (two BIRD gold queries exceed the 30 s timeout). If it does not, the evaluator or data layout is broken — check this before trusting any model number.

Deploying to Modal rents a GPU and costs money: never run `modal deploy` / `modal run` without the user asking for it.

## Architecture

Flow of one run (`run.py`): `load_examples` → `METHODS[name](example, llm, cfg)` per example in a thread pool → append to `predictions.jsonl` → `evaluate_file` → `results.jsonl` + `metrics.json`. Output folder is `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`; re-running the same command resumes by skipping ids already in `predictions.jsonl`.

Things that span files and are easy to get wrong:

- **Data comes from two places.** The Hugging Face datasets (`hoadm/vispider`, `hoadm/vibird`) hold only questions and gold SQL. The SQLite files come from the original Spider and BIRD releases. `data.db_path()` encodes the mapping (ViSpider train/dev → `data/spider/database`, test → `data/spider/test_database`; ViBIRD → `data/bird/<split>_databases`). BIRD train databases are not downloaded by default (`--bird-train`).
- **`Example` hides dataset differences.** Gold SQL is `query` in ViSpider and `SQL` in ViBIRD; `evidence` exists only in ViBIRD; `difficulty` only in ViBIRD dev. Vietnamese fields carry a `_vi` suffix and `--lang en` switches to the original English ones (useful for measuring the cross-lingual gap). Schema names and stored values are always English.
- **`executor.execute()` is the only way SQL gets run**, for evaluation and for feedback alike. It opens the database read-only (model-written SQL is untrusted), enforces a wall-clock timeout via a SQLite progress handler, and returns an `ExecResult` instead of raising on SQL errors. `ExecResult.error` / `rows` are the raw material for execution-feedback methods; use `max_rows` when the result is only going to be shown to a model.
- **Adding a method** = a function `(example, llm, cfg) -> {"sql": ..., ...extra logged fields}` registered in `methods/__init__.py::METHODS`. A method must never touch `example.gold_sql` or gold execution results (only the `gold` oracle does); feedback must come from executing the model's own SQL.
- **`configs/models.yaml` is read by both sides**: `modal_apps/serve_vllm.py` (weights, revision, vLLM flags) and `llm.py` (request parameters such as temperature and `extra_body`). The YAML key is the `--model` value, the vLLM served-model name, and the Modal app suffix (`vits-<key>`). All models share `max_model_len` and greedy decoding so comparisons are fair. Qwen3.5 is a thinking model; thinking is disabled in its `extra_body` for baseline parity.
- **`serve_vllm.py` is imported twice** — locally, where it reads the YAML and builds the `vllm serve` command, and inside the container, where it reads that command back from the image environment. Keep anything that needs repo files inside the `modal.is_local()` branch. It uses Modal's `@app.server` API with `unauthenticated=True`; access control is vLLM's own `VLLM_API_KEY`, supplied by the Modal secret `vits-vllm`. The script has been import-checked but not yet deployed.

## Evaluation rules

- EX = prediction executes and returns the same **set** of rows as gold (BIRD's official definition, applied to ViSpider as well). Row order and duplicates are ignored; column order matters. ViSpider numbers can therefore differ slightly from Spider's official test-suite evaluator — say so when comparing with published results.
- The denominator is every example the run covers (split, cut by `--limit`). A missing prediction counts as wrong, so partial or failed runs cannot look better than they are. Keep it that way.
- Gold SQL and database paths are always taken from the dataset files, never from `predictions.jsonl`.
- Dev sets are for reporting. Anything tuned on examples (few-shot pools, fine-tuning data, repair prompts) must draw from train.
