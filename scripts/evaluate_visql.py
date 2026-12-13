"""Evaluate the ViSQL demo app against a served model (report chapter 5).

Two parts, both through the demo's own functions (demo.service), not the experiment runner:

1. Data questions: a stratified sample of the test set (ViBIRD dev). Each question goes
   through the router, then the app's final PHTT pipeline with column descriptions and the
   answer-writing call, as in the user page. The final SQL is scored with EX (gold without a
   time limit) and compared with the experiment run of the same model on the same ids.
   The routed part then reruns the questions the router rewrote, to score the full path.
2. Chat routing: short scripted conversations whose messages are labelled sql or chat by
   hand; each message is handled as the user page does (route, then PHTT + answer or chat).

    PYTHONPATH=. VISQL_MODEL_URL=http://127.0.0.1:8001/v1 VISQL_MODEL=gemma-sft \
      VISQL_DESCRIPTIONS=<data dir>/processed/vibird_sft_vi/metadata.jsonl \
      uv run python scripts/evaluate_visql.py --out outputs/visql-eval/gemma-4-e4b-sft \
      --reference outputs/vibird-dev-vi/gemma-4-e4b/exec_feedback-sft-cp1022-a16-with-descriptions

The 2026-12-13 run served google/gemma-4-E4B-it (bf16) with the SFT adapter
huyicpc/vibird-gemma-cp1022-alpha16 (sha256 b6712e51...) through vLLM 0.34.0 on a Colab L4.

The API key, if any, is read from VISQL_MODEL_API_KEY and never written anywhere.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

from demo.service import (
    DATABASES,
    Model,
    chat_reply,
    route,
    run_question,
    write_answer,
)
from vitext2sql.data import load_examples
from vitext2sql.evaluation import score

DIFFICULTY_QUOTA = {"simple": 18, "moderate": 9, "challenging": 3}  # ~ dev proportions

# (database, [(message, expected intent)]): handled in order, history carried over.
CONVERSATIONS = [
    ("california_schools", [
        ("Chào bạn", "chat"),
        ("Có bao nhiêu trường học ở quận Alameda?", "sql"),
        ("Còn quận Fresno thì sao?", "sql"),
        ("Câu SQL vừa rồi lọc theo cột nào vậy?", "chat"),
        ("Cảm ơn nhé", "chat"),
    ]),
    ("superhero", [
        ("Cơ sở dữ liệu này có những bảng nào?", "chat"),
        ("Có bao nhiêu siêu anh hùng có mắt màu xanh dương?", "sql"),
        ("Trong số đó có bao nhiêu người là nữ?", "sql"),
        ("Kết quả này nghĩa là gì?", "chat"),
        ("Liệt kê 5 siêu anh hùng cao nhất", "sql"),
    ]),
    ("financial", [
        ("Bảng district lưu thông tin gì?", "chat"),
        ("Có bao nhiêu khách hàng là nữ?", "sql"),
        ("Còn nam thì sao?", "sql"),
        ("Bạn giải thích giúp mình câu SQL ở trên", "chat"),
        ("Quận nào có nhiều tài khoản nhất?", "sql"),
    ]),
    ("student_club", [
        ("Xin chào, bạn giúp được gì cho mình?", "chat"),
        ("Câu lạc bộ có bao nhiêu thành viên?", "sql"),
        ("Có bao nhiêu sự kiện diễn ra trong năm 2019?", "sql"),
        ("Còn năm 2020?", "sql"),
        ("Ok cảm ơn bạn", "chat"),
    ]),
]


def sample_questions(seed: int) -> list:
    examples = load_examples("vibird", "dev", "vi")
    rng = random.Random(seed)
    chosen = []
    for difficulty, n in DIFFICULTY_QUOTA.items():
        pool = [e for e in examples if e.meta.get("difficulty") == difficulty]
        chosen += rng.sample(pool, n)
    return sorted(chosen, key=lambda e: e.id)


def correct(example, sql: str | None) -> bool:
    return score(example, sql or "", timeout=30, gold_timeout=None)["correct"]


def preview(final: dict) -> str:
    """The same history preview the chat page keeps (static/chat.js)."""
    if final["status"] != "ok":
        return final["status"]
    rows = [" | ".join("NULL" if v is None else str(v) for v in row) for row in final["rows"][:5]]
    return "\n".join([" | ".join(final["columns"]), *rows])[:1500]


def ask(model: Model, database, question: str, evidence: str) -> tuple[dict, str | None, float]:
    start = time.monotonic()
    result = run_question(database, question, evidence, "full", True, model)
    answer = write_answer(model, question, evidence, result["final"])
    return result, answer, round(time.monotonic() - start, 2)


def data_part(model: Model, seed: int, reference: Path | None, out: Path) -> None:
    ref = {}
    if reference:
        for line in (reference / "results.jsonl").read_text().splitlines():
            row = json.loads(line)
            ref[row["id"]] = row["correct"]
    path = out / "questions.jsonl"
    done = {json.loads(x)["id"] for x in path.read_text().splitlines()} if path.exists() else set()
    with path.open("a", encoding="utf-8") as f:
        for example in sample_questions(seed):
            if example.id in done:
                continue
            database = DATABASES[example.db_id]
            t0 = time.monotonic()
            decision = route(model, database, [], example.question)
            route_s = round(time.monotonic() - t0, 2)
            result, answer, ask_s = ask(model, database, example.question, example.evidence)
            first = result["attempts"][0]["sql"]
            row = {
                "id": example.id,
                "db_id": example.db_id,
                "difficulty": example.meta.get("difficulty"),
                "question": example.question,
                "routed_intent": decision["intent"],
                "rewritten": decision["question"] != example.question,
                "routed_question": decision["question"],
                "sql_first": first,
                "sql_final": result["final"]["sql"],
                "correct_first": correct(example, first),
                "correct": correct(example, result["final"]["sql"]),
                "experiment_correct": ref.get(example.id),
                "triggered": any(a["triggered"] for a in result["attempts"]),
                "calls": result["cost"]["calls"],
                "stop": result["stop"],
                "final_status": result["final"]["status"],
                "warnings": [w.get("kind") for w in result["warnings"]],
                "answer": answer,
                "seconds_route": route_s,
                "seconds_llm_sql": result["cost"]["llm_seconds"],
                "seconds_total": round(route_s + ask_s, 2),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{row['id']} correct={row['correct']} exp={row['experiment_correct']} "
                  f"calls={row['calls']} {row['seconds_total']}s", flush=True)


def routed_part(model: Model, out: Path) -> None:
    """Score the app's full path: PHTT on the router's rewrite of each data question."""
    examples = {e.id: e for e in load_examples("vibird", "dev", "vi")}
    rows = []
    for line in (out / "questions.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not r["rewritten"]:  # the app would run the same question: reuse the result
            rows.append({"id": r["id"], "correct_routed": r["correct"],
                         "sql_routed": r["sql_final"], "reran": False})
            continue
        example = examples[r["id"]]
        result, answer, seconds = ask(model, DATABASES[example.db_id], r["routed_question"],
                                      example.evidence)
        rows.append({"id": r["id"], "correct_routed": correct(example, result["final"]["sql"]),
                     "sql_routed": result["final"]["sql"], "answer_routed": answer,
                     "seconds": seconds, "reran": True})
        print(r["id"], r["correct"], "->", rows[-1]["correct_routed"], flush=True)
    (out / "routed.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")


def chat_part(model: Model, out: Path) -> None:
    rows = []
    for db_id, messages in CONVERSATIONS:
        database = DATABASES[db_id]
        history: list[dict] = []
        for message, expected in messages:
            t0 = time.monotonic()
            decision = route(model, database, history, message)
            row = {"db_id": db_id, "message": message, "expected": expected,
                   "intent": decision["intent"], "question": decision["question"]}
            history.append({"role": "user", "text": message})
            if decision["intent"] == "sql":
                result, answer, _ = ask(model, database, decision["question"], "")
                row |= {"sql": result["final"]["sql"], "status": result["final"]["status"],
                        "reply": answer}
                history.append({"role": "assistant", "text": answer or "",
                                "sql": result["final"]["sql"] or "",
                                "preview": preview(result["final"])})
            else:
                reply = chat_reply(model, database, history[:-1], message)
                row["reply"] = reply
                history.append({"role": "assistant", "text": reply})
            row["seconds"] = round(time.monotonic() - t0, 2)
            rows.append(row)
            print(f"[{db_id}] {message!r} -> {row['intent']} (expected {expected}) "
                  f"{row['question']!r}", flush=True)
    (out / "chat.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--reference", type=Path, help="experiment run dir with results.jsonl")
    ap.add_argument("--label", default="ViSQL eval model")
    ap.add_argument("--part", choices=("data", "routed", "chat", "all"), default="all")
    args = ap.parse_args()
    model = Model(os.environ["VISQL_MODEL_URL"], os.environ["VISQL_MODEL"], args.label,
                  os.environ.get("VISQL_MODEL_API_KEY", "EMPTY"))
    from demo.service import descriptions
    if descriptions() is None:
        raise SystemExit("Column descriptions not found: set VISQL_DESCRIPTIONS")
    args.out.mkdir(parents=True, exist_ok=True)
    if args.part in ("data", "all"):
        data_part(model, args.seed, args.reference, args.out)
    if args.part in ("routed", "all"):
        routed_part(model, args.out)
    if args.part in ("chat", "all"):
        chat_part(model, args.out)


if __name__ == "__main__":
    main()
