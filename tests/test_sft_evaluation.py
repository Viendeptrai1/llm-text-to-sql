"""CPU direct-generation and real SQLite scoring boundaries for SFT evaluation."""

import json
import sqlite3

import pytest

from vitext2sql.data import Example
from vitext2sql.training.evaluation import _counts, _summarize, evaluate_sql


@pytest.fixture
def direct_model():
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    tokenizers = pytest.importorskip("tokenizers")
    peft = pytest.importorskip("peft")
    # A genuine tiny Qwen2 executes its normal greedy decoder. Zero logits select
    # token zero deterministically: this token decodes to a complete SQL query.
    backend = tokenizers.Tokenizer(
        tokenizers.models.WordLevel(
            {
                "SELECT 1": 0,
                "<eos>": 1,
                "<pad>": 2,
                "<unk>": 3,
                "system": 4,
                "user": 5,
                "assistant": 6,
            },
            unk_token="<unk>",
        )
    )
    backend.pre_tokenizer = tokenizers.pre_tokenizers.Whitespace()
    tokenizer = transformers.PreTrainedTokenizerFast(
        tokenizer_object=backend,
        eos_token="<eos>",
        pad_token="<pad>",
        unk_token="<unk>",
        chat_template=(
            "{% for message in messages %}{{ message['role'] }} {{ message['content'] }} "
            "{% endfor %}{% if add_generation_prompt %}assistant{% endif %}"
        ),
    )
    model = transformers.Qwen2ForCausalLM(
        transformers.Qwen2Config(
            vocab_size=len(tokenizer),
            hidden_size=8,
            intermediate_size=16,
            num_hidden_layers=1,
            num_attention_heads=2,
            num_key_value_heads=1,
            max_position_embeddings=256,
            eos_token_id=1,
            pad_token_id=2,
            tie_word_embeddings=False,
            use_cache=False,
        )
    )
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
    model = peft.get_peft_model(
        model,
        peft.LoraConfig(
            r=2,
            lora_alpha=2,
            lora_dropout=0,
            target_modules=["q_proj"],
            task_type="CAUSAL_LM",
        ),
    )
    return model, tokenizer


@pytest.fixture
def sql_examples(tmp_path):
    database = tmp_path / "fixture.sqlite"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE values_table (v INTEGER)")
        connection.executemany("INSERT INTO values_table VALUES (?)", [(1,), (2,), (2,)])
    return [
        Example(
            id=identifier,
            dataset="fixture",
            split="train",
            db_id="fixture",
            question="Câu hỏi",
            evidence="",
            gold_sql=gold,
            db_path=database,
            meta={"sql_class": sql_class},
        )
        for identifier, gold, sql_class in [
            ("one", "SELECT v FROM values_table WHERE v = 1", "simple"),
            ("two", "SELECT v FROM values_table WHERE v = 2", "simple"),
            ("empty", "SELECT v FROM values_table WHERE v = 9", "moderate"),
        ]
    ]


def _records(tokenizer, examples):
    records = []
    for example in examples:
        messages = [
            {"role": "system", "content": "Viết một câu SQL."},
            {"role": "user", "content": example.question},
            {"role": "assistant", "content": "assistant_gold_secret SELECT 999999"},
        ]
        records.append(
            {
                "id": example.id,
                "db_id": example.db_id,
                "messages": messages,
                "meta": example.meta,
                "prompt_tokens": len(
                    tokenizer.apply_chat_template(
                        messages[:2],
                        tokenize=True,
                        add_generation_prompt=True,
                        truncation=False,
                    )
                ),
            }
        )
    return records


def _config():
    return {
        "evaluation": {
            "sql_timeout_s": None,
            "do_sample": False,
            "num_beams": 1,
            "max_new_tokens": 1,
            "repetition_penalty": 1.0,
        },
        "model": {"hf_id": "local-tiny-qwen2", "revision": "test"},
    }


def _checkpoint(tmp_path):
    path = tmp_path / "checkpoint"
    path.mkdir()
    (path / "checkpoint_manifest.json").write_text('{"step": 1}', encoding="utf-8")
    return path


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_direct_qwen_generation_real_sql_scores_and_restores_state(
    direct_model, sql_examples, tmp_path, monkeypatch
):
    from vitext2sql import evaluation

    original_score = evaluation.score
    scored = []

    def unlimited_score(example, sql, *, timeout):
        assert timeout is None
        scored.append(example.id)
        return original_score(example, sql, timeout=timeout)

    monkeypatch.setattr(evaluation, "score", unlimited_score)
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples)
    model.train()
    model.get_input_embeddings().eval()
    modes = [module.training for module in model.modules()]
    metrics = evaluate_sql(
        model, tokenizer, records, sql_examples, _config(), tmp_path / "base", base=True
    )
    assert scored == [example.id for example in sql_examples]
    assert metrics["status"] == "completed"
    assert metrics["n"] == 3
    assert metrics["ex"] == 33.33
    assert metrics["executable"] == 100
    assert metrics["timeout_rate"] is None
    assert metrics["rates"]["ex"] == {"numerator": 1, "denominator": 3, "fraction": 1 / 3}
    assert metrics["rates"]["truncation"]["numerator"] == 3
    assert metrics["breakdown"]["sql_class"]["simple"]["n"] == 2
    assert metrics["breakdown"]["difficulty"]["N/A"]["n"] == 3
    assert [module.training for module in model.modules()] == modes
    assert model.config.use_cache is False
    assert not model.get_submodule(
        "base_model.model.model.layers.0.self_attn.q_proj"
    ).disable_adapters
    predictions = _jsonl(tmp_path / "base" / "predictions.jsonl")
    assert [row["sql"] for row in predictions] == ["SELECT 1"] * 3
    assert all(
        row["output_tokens"] == 1 and row["finish_reason"] == "length" for row in predictions
    )
    assert all("assistant_gold_secret" not in row["text"] for row in predictions)
    results = _jsonl(tmp_path / "base" / "results.jsonl")
    assert [row["correct"] for row in results] == [True, False, False]
    assert results[0]["gold_sql"] == sql_examples[0].gold_sql
    assert (tmp_path / "base" / "config.json").exists()


def test_resume_skips_successful_generation_and_repairs_torn_tail(
    direct_model, sql_examples, tmp_path, monkeypatch
):
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples[:1])
    path = tmp_path / "base"
    evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    with (path / "predictions.jsonl").open("ab") as handle:
        handle.write(b'{"id":')

    # A resumed successful ID must not invoke generation again.
    def forbidden(*args, **kwargs):
        raise AssertionError("successful prediction was regenerated")

    monkeypatch.setattr(model, "generate", forbidden)
    metrics = evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    assert metrics["completed"] is True
    assert len(_jsonl(path / "predictions.jsonl")) == 1
    assert len(_jsonl(path / "results.jsonl")) == 1


def test_interruption_keeps_denominator_and_retries_pending_ids(
    direct_model, sql_examples, tmp_path, monkeypatch
):
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples)
    original = model.generate
    calls = 0

    def interrupted(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise KeyboardInterrupt
        return original(*args, **kwargs)

    monkeypatch.setattr(model, "generate", interrupted)
    path = tmp_path / "base"
    with pytest.raises(KeyboardInterrupt):
        evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    metrics = _json(path / "metrics.json")
    assert metrics["status"] == "interrupted"
    assert metrics["n"] == 3
    assert metrics["ex"] == 33.33
    assert metrics["rates"]["missing"]["numerator"] == 2
    assert model.config.use_cache is False
    monkeypatch.setattr(model, "generate", original)
    completed = evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    assert completed["status"] == "completed"
    assert len(_jsonl(path / "predictions.jsonl")) == 3


def test_generation_error_is_sanitized_incomplete_and_retryable(
    direct_model, sql_examples, tmp_path, monkeypatch
):
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples[:1])
    original = model.generate

    def failed(*args, **kwargs):
        raise RuntimeError("token=TOP_SECRET request headers")

    monkeypatch.setattr(model, "generate", failed)
    path = tmp_path / "base"
    metrics = evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    assert metrics["status"] == "incomplete"
    assert metrics["n"] == 1 and metrics["ex"] == 0
    assert metrics["rates"]["generation_error"]["numerator"] == 1
    assert metrics["rates"]["missing"]["numerator"] == 1
    assert metrics["rates"]["empty_prediction"]["numerator"] == 0
    for filename in ("predictions.jsonl", "results.jsonl", "metrics.json"):
        assert "TOP_SECRET" not in (path / filename).read_text(encoding="utf-8")
    monkeypatch.setattr(model, "generate", original)
    metrics = evaluate_sql(model, tokenizer, records, sql_examples, _config(), path, base=True)
    assert metrics["completed"] is True
    assert [row["attempt"] for row in _jsonl(path / "predictions.jsonl")] == [1, 2]
    assert len(_jsonl(path / "results.jsonl")) == 2


@pytest.mark.parametrize("change", ["prompt", "max_new_tokens", "ids", "checkpoint"])
def test_resume_rejects_foreign_identity(direct_model, sql_examples, tmp_path, change):
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples[:1])
    config = _config()
    checkpoint = _checkpoint(tmp_path)
    path = tmp_path / "adapter"
    evaluate_sql(model, tokenizer, records, sql_examples, config, path, checkpoint=checkpoint)
    if change == "prompt":
        records[0]["messages"][1]["content"] += " changed"
    elif change == "max_new_tokens":
        config["evaluation"]["max_new_tokens"] = 2
    elif change == "ids":
        records = _records(tokenizer, sql_examples[:2])
    else:
        (checkpoint / "checkpoint_manifest.json").write_text('{"step": 2}', encoding="utf-8")
    with pytest.raises(ValueError, match="binding changed"):
        evaluate_sql(model, tokenizer, records, sql_examples, config, path, checkpoint=checkpoint)
    assert len(_jsonl(path / "predictions.jsonl")) == 1


def test_paired_completed_base_path_and_checkpoint_generation(direct_model, sql_examples, tmp_path):
    model, tokenizer = direct_model
    records = _records(tokenizer, sql_examples)
    base_dir = tmp_path / "base"
    evaluate_sql(model, tokenizer, records, sql_examples, _config(), base_dir, base=True)
    metrics = evaluate_sql(
        model,
        tokenizer,
        records,
        sql_examples,
        _config(),
        tmp_path / "adapter",
        checkpoint=_checkpoint(tmp_path),
        base_results=base_dir / "results.jsonl",
    )
    assert metrics["paired"]["both_right"]["numerator"] == 1
    assert metrics["paired"]["both_wrong"]["numerator"] == 2
    assert metrics["paired"]["wrong_to_right"]["numerator"] == 0
    assert metrics["paired"]["right_to_wrong"]["numerator"] == 0
    assert metrics["paired"]["ex_delta_percentage_points"] == 0
    with pytest.raises(TypeError, match="results.jsonl path"):
        evaluate_sql(
            model,
            tokenizer,
            records,
            sql_examples,
            _config(),
            tmp_path / "invalid",
            checkpoint=tmp_path / "checkpoint",
            base_results=[],
        )


def test_sql_error_empty_prediction_and_empty_result_are_distinct(sql_examples):
    from vitext2sql import evaluation

    # Exercise the real read-only executor: empty rows are a valid answer, while
    # an empty string or an invalid column is not executable.
    empty_answer = evaluation.score(
        sql_examples[2], "SELECT v FROM values_table WHERE v = 9", timeout=None
    )
    assert empty_answer["correct"] is True and empty_answer["pred_executable"] is True
    empty_sql = evaluation.score(sql_examples[2], "", timeout=None)
    invalid_sql = evaluation.score(
        sql_examples[2], "SELECT nonexistent FROM values_table", timeout=None
    )
    assert not empty_sql["pred_executable"]
    assert not invalid_sql["pred_executable"]
    rows = [
        {**empty_answer, "missing": False, "empty_prediction": False, "sql_error": False},
        {**empty_sql, "missing": False, "empty_prediction": True, "sql_error": False},
        {**invalid_sql, "missing": False, "empty_prediction": False, "sql_error": True},
    ]
    counts = _counts(rows)
    assert counts["ex"] == 33.33
    assert counts["counts"]["empty_prediction"] == 1
    assert counts["counts"]["sql_error"] == 1
    assert counts["counts"]["missing"] == 0


def test_paired_metrics_count_improvements_regressions_and_all_ids(sql_examples):
    records = [{"id": example.id, "prompt_tokens": 3000, "meta": {}} for example in sql_examples]
    rows = [
        {"id": example.id, "correct": correct, "pred_executable": True, "missing": False}
        for example, correct in zip(sql_examples, [True, False, False], strict=True)
    ]
    baseline = [
        {**row, "correct": correct} for row, correct in zip(rows, [False, True, False], strict=True)
    ]
    metrics = _summarize(
        rows,
        records,
        {example.id: example for example in sql_examples},
        status="completed",
        fingerprint="fixture",
        base_rows=baseline,
    )
    assert metrics["paired"]["wrong_to_right"]["numerator"] == 1
    assert metrics["paired"]["right_to_wrong"]["numerator"] == 1
    assert metrics["paired"]["both_wrong"]["numerator"] == 1
    assert metrics["paired"]["both_right"]["numerator"] == 0
    assert metrics["breakdown"]["prompt_tokens"]["2049-4096"]["n"] == 3


def test_effective_eos_stops_real_generation(direct_model, sql_examples, tmp_path):
    model, tokenizer = direct_model
    # The real model deterministically selects token zero. Its generation
    # configuration allows EOS zero as well as tokenizer EOS one.
    model.generation_config.eos_token_id = [0, tokenizer.eos_token_id]
    records = _records(tokenizer, sql_examples[:1])
    config = _config()
    config["evaluation"]["max_new_tokens"] = 4
    path = tmp_path / "eos"
    metrics = evaluate_sql(model, tokenizer, records, sql_examples, config, path, base=True)
    prediction = _jsonl(path / "predictions.jsonl")[0]
    assert prediction["output_tokens"] == 1
    assert prediction["finish_reason"] == "eos"
    assert prediction["truncated"] is False
    assert metrics["rates"]["truncation"]["numerator"] == 0
    assert _json(path / "config.json")["generation"]["eos_token_id"] == [0, 1]
