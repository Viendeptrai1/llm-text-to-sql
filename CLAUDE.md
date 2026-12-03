# CLAUDE.md

Research code for a Vietnamese Text-to-SQL thesis on **ViBIRD** (the only dataset). Two methods are compared against zero-shot: inference-time **execution feedback** (`exec_feedback`, PHTT) and **LoRA SFT on the bf16 base** of Qwen2.5-Coder-7B and Gemma 4 E4B (Vietnamese question/evidence + English schema and all column descriptions → gold SQL). The report frames them by error type: feedback can only fix errors that show when the SQL runs; silent errors need SFT. PHTT results are final (`docs/ket-qua.md`); SFT was trained on 2026-12-02 (one shared recipe `notebooks/sft/configs/shared_sft_lora_bf16.yaml`, `--model` picks the base; checkpoint and inference LoRA alpha chosen on tune: Qwen 511 α32, Gemma 1022 α16; see `notebooks/sft/`). SFT + PHTT dev runs are `exec_feedback-sft-cp511-a32` and `exec_feedback-sft-cp1022-a16`; their first attempt is the reported SFT zero-shot, as the PHTT run's first attempt is the reported base. The old QLoRA adapter (checkpoint 1022) is dropped from the report. Keep the two methods independent: no feedback trajectories, synthetic-SQL filtering or repair-policy training. Model-specific SFT handling lives only in `training/config.py::SFT_MODELS` and `modal_training.py::MODELS`. Gemma needs transformers 5, so its SFT uses the `preflight-gemma`/`train-gemma` groups (never mixed with `preflight`/`train`). Pick inference settings (checkpoint, LoRA alpha) on tune only, never on dev.

The user writes in Vietnamese. README and docs are Vietnamese; code, identifiers and comments are English. Docs: `docs/du-lieu.md`, `docs/phuong-phap.md` (method design and thesis method-chapter outline: keep in sync with code), `docs/ket-qua.md`, `docs/van-hanh.md`. `docs/chon-mo-hinh.md`, `docs/ket-qua-dev-test.md` and `notebooks/EDA/02_xu_ly/bao-cao-xu-ly-vibird.md` are historical logs: fix links only, do not rewrite.

## Commands

```bash
uv sync
uv run pytest && uv run ruff check .        # tests need no downloaded data; do NOT run `ruff format .` repo-wide
uv run vits-run --dataset vibird --method gold   # must give ~99.87% on dev; if not, evaluator/data is broken
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model qwen2.5-coder-7b --method zero_shot --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions
uv run vits-eval | vits-analyze outputs/<...>/predictions.jsonl
uv run vits-prepare-run --inspect | vits-train ...   # SFT; see docs/van-hanh.md
```

Never run `modal deploy`/`modal run`, Colab/Kaggle GPU jobs, or touch the SSH serving services (`vits-model@*`, `vits-call@*`) unless the user asks: they cost money or are live deployments.

## Layout

`src/vitext2sql/`: core (`data`, `schema`, `prompts`, `llm`, `executor`, `evaluation`, `statistics`, `feedback`, `methods/`, `run`), plus `preparation/` (SFT packaging), `analysis/` (EDA computations), `training/` (LoRA/QLoRA trainer and CLIs). `notebooks/` holds all user-facing work by stage: `EDA/` (`01_truoc_xu_ly/` raw-data EDA and audit, `02_xu_ly/` SFT packaging, `03_sau_xu_ly/` post-processing views), `data_preparation/` (only the four frozen review JSONs), `sft/`, `11_ket_qua_sft/`, `benchmark/` (notebook 14: PHTT benchmark and chapter 4 figures, plots in `benchmark/plots/benchmark_plots.py`); shared figure style and cross-stage charts in `notebooks/common/`. `scripts/` holds orchestration; `notebooks/sft/configs/model_registry.yaml` is read by both the serving side (`scripts/vllm_cmd.py`, `notebooks/sft/modal_apps/serve_inference.py`) and `llm.py`.

## Rules that are easy to break

- **Frozen bytes.** `data/processed/vibird_sft_vi/manifest.json` hashes source files by path, including the four review JSONs in `notebooks/data_preparation/`. Do not move, rename or reformat them. Never edit manifests, receipts, `run.json` or checkpoints of past runs. A refactor creates a new source identity; old runs audit/resume from their own release.
- **Notebooks that write data.** Notebooks are numbered 01–11 and 14 in run order and run with `uv run --group eda python scripts/run_notebooks.py` (read-only). Only `04_sang_loc_vibird` (rewrites `data/processed/vibird_sft_en/`) and `05_chuan_bi_sft_tieng_viet` (rewrites `data/processed/vibird_sft_vi/`, the trained package) build data, and only when `VITS_REBUILD=1` (`--rebuild`); `safe_output.archive_before_rebuild` first copies the old folder to `data/archives/`. Never rebuild just to check that a notebook runs. `01_tai_du_lieu` downloads only when data is missing or `VITS_DOWNLOAD=1`.
- **`executor.execute()` is the only way SQL runs**: read-only, timeout through a progress handler, returns `ExecResult` instead of raising. Model SQL is untrusted.
- **A method** is `(example, llm, cfg) -> {"sql": ..., ...}` in `methods/__init__.py::METHODS`. Only the `gold` oracle may read `example.gold_sql`; feedback comes only from executing the model's own SQL.
- **Execution feedback** = model-free `feedback.py` + loop `methods.exec_feedback`. Ablation axes are the `FeedbackConfig` fields (`--fb-trigger/-value-hints/-schema-hints/-rows/-rounds/-content/-diagnostics/-suspect`); the variant slug becomes the output tag. Defaults are the basic version (v2) so old runs reproduce; the final PHTT adds `--fb-diagnostics --fb-suspect zero_result,vi_literal` (`diagnostics.py`).
- **Output folders** `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`; rerunning resumes. Use a new tag when the prompt or SQL timeout policy changes. Runs generate with a 30 s SQL limit (the PHTT loop's own limit; Huy's SFT selection used `--timeout none`). Reported dev numbers are re-scored with `scripts/rescore_timeouts.py`: model SQL 300 s, gold SQL unlimited, only rows that hit a limit re-executed (`--reuse-finished`); `metrics.json`/`analysis.json` keep the old policy under `rescored`. Never mix policies in one table without saying so.
- **Data**: HF `hoadm/vibird` + BIRD SQLite (`data.db_path()`); `VITS_DATA_DIR` overrides. On Kaggle, copy databases off `/kaggle/input` (`scripts/kaggle_data.sh`) or gold drops to ~80%.

- **Few-shot** (`fewshot.py`): examples from `fit` only (`--shots`, `--shot-select similar|random`), works with `few_shot` and `exec_feedback`.
- **`demo/`**: local web app (`python -m demo`, MLX or `VISQL_MODEL_URL`) reusing the repo's prompts, feedback and executor.

## Evaluation

- EX = same **set** of rows as gold (BIRD definition): row order and duplicates ignored, column order matters.
- Denominator = every example in the run; missing predictions count as wrong.
- Gold SQL and DB paths come from dataset files, never from `predictions.jsonl`.
- Use `tune` (551) for model, prompt and checkpoint selection and `fit` for training data (`splits/vibird_train.json`). ViBIRD dev (1,534) is for reporting only, once per final config, and is never filtered. There is no test split.
- Do not compare numbers across backends (vLLM bf16/L4 vs Transformers NF4/T4) as if they were matched.

## Charts and notebooks

- **Before creating or changing any chart, use the local reference at `third_party/figures4papers/`** ([upstream](https://github.com/ChenLiu-1996/figures4papers)). Read its `scientific-figure-making/SKILL.md`, `references/design-theory.md`, `references/api.md` and a relevant `figure_*` example first.
- If the folder is missing, clone it with `git clone --depth 1 https://github.com/ChenLiu-1996/figures4papers.git third_party/figures4papers`. Update only on request (`git -C third_party/figures4papers pull --ff-only`). It is a reference, not a library: adapt its Matplotlib patterns; do not import from it, run its scripts or modify it.
- Use its palette, sans-serif fonts with Vietnamese glyphs, no top/right spines, and count axes from zero.
- **Notebook code layout.** Keep notebooks short: setup, load data, call functions, show tables, explain. All plotting code (and any helper longer than a few lines) goes in **one `.py` file per stage folder**, inside a `plots/` subfolder next to the notebooks: `notebooks/EDA/01_truoc_xu_ly/plots/raw_plots.py`, `02_xu_ly/plots/processing_plots.py`, `03_sau_xu_ly/plots/processed_plots.py`, `notebooks/11_ket_qua_sft/plots/sft_report.py`. A notebook adds its stage `plots/` folder to `sys.path` and imports only from that one file. Do not define plotting functions or write `plt`/`ax` drawing code inside `.ipynb` cells. Charts used by several stages live once in `notebooks/common/shared_plots.py` and are re-exported by each stage file; the shared style (`PALETTE`, `apply_figure_style`, `finalize_figure`) is `notebooks/common/figure_style.py`. Add a new stage folder the same way.
- Each plotting cell displays its image inline (explicit IPython display, then close the figure) and exports PNG at 300 DPI plus PDF to a stable path under `notebooks/<stage>/figures/` (gitignored).
- **Chart text is minimal (figures4papers style).** Titles are a 1–4 word noun phrase (`Train`, `Sàng lọc dữ liệu`, `EX theo độ khó`); no counts, `n=`, dataset prefix, explanation or second line in titles, legends or suptitles. Axis labels are `Đại lượng (đơn vị)`, e.g. `Câu hỏi (%)`, `Độ dài (ký tự)`. Legends are frameless and name only the series. Sample sizes, missing data and caveats go in the notebook markdown, not on the figure; exact values may go on bars.
- Write EDA notebooks for non-technical readers: short natural Vietnamese, one purpose per cell, plain pandas/Matplotlib. Before every chart put a heading and a 2–4 sentence paragraph saying what it shows, what each axis measures (with units) and how to read it. State findings only when the executed output supports them.
