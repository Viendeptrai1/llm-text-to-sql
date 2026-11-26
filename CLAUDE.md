# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Research code for an undergraduate thesis (tiểu luận chuyên ngành): **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** — improving LLM Text-to-SQL on Vietnamese questions using execution feedback.

The research plan uses execution feedback in two places: at **inference** (the model repairs its SQL after seeing what happened when it ran) and at **training** (fine-tuning on data built or filtered by execution). The goal is a comparison across several models and several methods to pick the best of each. The shared infrastructure, a zero-shot baseline, the inference-time feedback method (`exec_feedback`) and a 12-model zero-shot selection on the tune subsets (docs/chon-mo-hinh.md: Qwen2.5-Coder-7B main, Gemma 4 E4B second) exist so far; README.md has the status table.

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

- **Data comes from two places.** The Hugging Face datasets (`hoadm/vispider`, `hoadm/vibird`) hold only questions and gold SQL. The SQLite files come from the original Spider and BIRD releases. `data.db_path()` encodes the mapping (ViSpider train/dev → `data/spider/database`, test → `data/spider/test_database`; ViBIRD → `data/bird/<split>_databases`). BIRD train databases are not downloaded by default (`--bird-train`). `VITS_DATA_DIR` overrides the data folder (data.py and download_data.py). On Kaggle the data comes from the private datasets `phanvin/vits-spider` and `phanvin/vits-bird`; `scripts/kaggle_data.sh` copies their databases to local disk (`WITH_BIRD_TRAIN=1` adds BIRD train) — never query `/kaggle/input` directly: it is slow enough that gold drops to ~80% on ViBIRD dev from timeouts. Kaggle takes about an hour to process a dataset with many CSVs (vits-bird), returning 403 until it is done; vits-spider holds only .sqlite + JSON and is ready in seconds.
- **`Example` hides dataset differences.** Gold SQL is `query` in ViSpider and `SQL` in ViBIRD; `evidence` exists only in ViBIRD; `difficulty` only in ViBIRD dev. Vietnamese fields carry a `_vi` suffix and `--lang en` switches to the original English ones (useful for measuring the cross-lingual gap). Schema names and stored values are always English.
- **`executor.execute()` is the only way SQL gets run**, for evaluation and for feedback alike. It opens the database read-only (model-written SQL is untrusted), enforces a wall-clock timeout via a SQLite progress handler, and returns an `ExecResult` instead of raising on SQL errors. `ExecResult.error` / `rows` are the raw material for execution-feedback methods; use `max_rows` when the result is only going to be shown to a model.
- **Adding a method** = a function `(example, llm, cfg) -> {"sql": ..., ...extra logged fields}` registered in `methods/__init__.py::METHODS`. A method must never touch `example.gold_sql` or gold execution results (only the `gold` oracle does); feedback must come from executing the model's own SQL.
- **Few-shot examples come from `fit` only** (`fewshot.py`): question (+ evidence) and gold SQL of other databases, no schema; `--shot-select similar` ranks the pool by TF-IDF over the question text, `random` is seeded by question id. `--shots` works with `few_shot` and with `exec_feedback` (whose first attempt is then few-shot); the target's own gold is never shown.
- **Execution feedback is split in two.** `feedback.py` is model-free: it classifies an `ExecResult` (error / timeout / empty / null / ok), looks up value hints, and builds the feedback message. `methods.exec_feedback` is the repair loop. The ablation axes are the `FeedbackConfig` fields (`--fb-trigger`, `--fb-value-hints`, `--fb-schema-hints`, `--fb-rows`, `--fb-rounds`); `--fb-content signal|none` turns the loop into the control experiments (signal only / self-review, see `scripts/report_controls.py`). The variant slug becomes the output-folder tag. `docs/phan-hoi-thuc-thi.md` is the design and doubles as the outline of the method chapter — keep it in sync with the code. `--served-model` lets a run hit Ollama locally (its 4096-token default context truncates long prompts silently: smoke tests only).
- **`configs/models.yaml` is read by both sides**: the serving side (`scripts/vllm_cmd.py` for Colab L4 / Kaggle T4, `modal_apps/serve_vllm.py` for Modal: weights, revision, context length, vLLM flags) and `llm.py` (request parameters, `extra_body`, plus `merge_system` for templates without a system role and `system_suffix` for tags such as Nemotron's `/no_think`). The YAML key is the `--model` value and the vLLM served-model name. It holds the 12 candidate models (≤10B, 2024–2026); all share greedy decoding, thinking switched off, and a 16k context, except where a 9B model in bf16 cannot hold it on 24 GB (per-entry overrides, each with the reason). Serving-only knobs (`--max-num-seqs`, `gpu_memory_utilization`, fixed KV size) must not change outputs; anything that could (context, prompt tags) is commented in the file and in docs/chon-mo-hinh.md.
- **`demo/` is a local web app** (`python -m demo`, MLX or `VISQL_MODEL_URL`): the query page reuses the repo's prompts, feedback and executor. Its **Rà nhãn** tab (`python -m demo --review-only`, no model) is where the author reviews hand labels: `demo/review.py` defines one `Task` per labelling job (error analysis, translation check), each with a sample + Claude's first-pass labels under `outputs/<folder>/` and a fixed blind subset of 30 for agreement. Labels Claude made are a first pass: say so wherever they are reported until the author's `review.jsonl` replaces them (the `report_*` scripts do that automatically).
- **Compute: Colab L4 is the working setup.** `colab` CLI session (`colab new -s vits --gpu L4`, 1.94 CU/h; `colab ssh -s vits -i ~/.config/colab-cli/colab_ssh_ed25519 -- CMD`, since `colab upload` fails on ~100 MB files: stream tarballs over ssh). `scripts/colab_setup.sh` installs vLLM + the project env and pulls all data from the private HF dataset `kotorii1/vits-data` (same layout as `data/`). `scripts/select_models.py` serves each model and runs zero-shot on the tune subsets. Recent huggingface_hub keeps weights in a shared `hub/blobs/`, so deleting `models--*` frees nothing (`prune_shared_blobs`). Stop sessions when done (`colab stop -s vits`). Kaggle sessions (T4 and CPU alike) get cancelled when container memory, page cache included, nears 30 GB, e.g. while copying BIRD train; use a Colab CPU runtime (`colab new -s NAME`, 0.08 CU/h, `SKIP_VLLM=1 VITS_DATA_INCLUDE=...` for colab_setup.sh) for CPU-only jobs.
- **`serve_vllm.py` is imported twice** — locally, where it reads the YAML and builds the `vllm serve` command, and inside the container, where it reads that command back from the image environment. Keep anything that needs repo files inside the `modal.is_local()` branch. It uses Modal's `@app.server` API with `unauthenticated=True`; access control is vLLM's own `VLLM_API_KEY`, supplied by the Modal secret `vits-vllm`. The script has been import-checked but not yet deployed.

## Evaluation rules

- EX = prediction executes and returns the same **set** of rows as gold (BIRD's official definition, applied to ViSpider as well). Row order and duplicates are ignored; column order matters. ViSpider numbers can therefore differ slightly from Spider's official test-suite evaluator — say so when comparing with published results.
- The denominator is every example the run covers (split, cut by `--limit`). A missing prediction counts as wrong, so partial or failed runs cannot look better than they are. Keep it that way.
- Gold SQL and database paths are always taken from the dataset files, never from `predictions.jsonl`.
- Dev/test are for reporting only: ViSpider dev + test and ViBIRD dev, each run once per final configuration. Model selection and method development (feedback design, prompts) use the `tune` subset of the train splits; fine-tuning data and few-shot pools come from `fit`. Both are whole-database subsets listed in `splits/<dataset>_train.json` (made by `scripts/make_splits.py`, selected with `--subset`); train examples whose gold SQL errors or times out, or whose gold answer is empty for the wrong reason (reads a table with no rows; filters on a value stored in another form — `scripts/check_gold.py`), are excluded there. Never filter dev/test; report the noisy-gold effect separately instead.

## Charts and figures

- Every chart in this project, including EDA notebooks, MUST follow [figures4papers](https://github.com/ChenLiu-1996/figures4papers). Read its `scientific-figure-making/SKILL.md`, `references/design-theory.md`, `references/api.md`, and a relevant `figure_*` example before creating or changing a chart.
- The local reference checkout is `third_party/figures4papers/` (gitignored). If absent, clone it with `git clone --depth 1 https://github.com/ChenLiu-1996/figures4papers.git third_party/figures4papers`. Update it explicitly with `git -C third_party/figures4papers pull --ff-only`; never download or update it automatically when running a notebook.
- This is a reference repository, not an installable plotting library. Adapt its documented Matplotlib patterns; do not execute upstream data-specific scripts or modify the checkout.
- Use its blue/green/red/neutral palette, sans-serif typography with Vietnamese glyph support, no top/right spines, and readable labels. Keep count axes at zero. Use consistent colors across panels.
- Display charts inline and export PNG at 300 DPI plus vector PDF with stable filenames under `EDA/figures/<dataset>/` for EDA. Keep generated figures out of git. Verify the rendered labels and layout after changes.

## EDA notebook writing

- Keep `EDA/*.ipynb` simple and readable by a customer without SQL or statistics training. Use short, natural Vietnamese prose; avoid academic framing, chat-like introductions, decorative formatting, and repeated explanations.
- Organize each notebook as a brief dataset overview, minimal setup, then separate split sections (ViSpider: Train, Dev, Test; ViBIRD: Train, Dev). Explain JSON fields once. Keep technical installation details in README rather than repeating them throughout the notebook.
- Give each code cell one clear purpose. Prefer straightforward pandas/Matplotlib code; use small helpers only for genuinely repeated work. Do not introduce classes, plotting frameworks, or large defensive scaffolding for EDA. Reuse the project's read-only executor for SQL.
- Immediately before EVERY chart's code cell, include a Markdown heading naming its subject and a short paragraph (usually 2–4 sentences) explaining what the chart helps the reader see, what the horizontal and vertical axes measure (with units), and how to read the marks. For non-axis charts, explain their visual encodings instead.
- Use everyday wording: explain histogram as counting databases in each group, and explain the box/median/mean of a boxplot when used. State the split, top-N restriction, logarithmic scale, or sampling if applicable. Do not label charts A/B/C/D merely to fill a template, and do not force every split to have the same number of charts.
- Keep the lead-in as a readable paragraph, not a technical checklist. Example: "Biểu đồ này cho biết câu hỏi thường dài bao nhiêu. Trục ngang là độ dài câu tính bằng ký tự, trục dọc là số câu hỏi nằm trong từng khoảng độ dài. Cột cao hơn nghĩa là có nhiều câu hỏi trong khoảng đó."
- Keep factual counts and conclusions grounded in executed results. Explain how to read a chart before it; add findings afterward only when supported by actual output. Never infer query difficulty from schema size alone.
- The figures4papers visual/export rules still apply. A simple notebook does not require extra charts, duplicate tables, or repeated statistics to look complete.
- Each plotting cell MUST emit its own image directly into that cell's notebook output, in addition to saving PNG/PDF. Use explicit IPython image display so this works without an interactive Matplotlib backend; close the figure afterward to avoid duplicate output. A saved-path message is not a substitute for an inline chart.
