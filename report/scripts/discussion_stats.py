"""Numbers for section 4.6 (Thảo luận). Read-only over outputs/.

Run from the repo root: `python3 report/scripts/discussion_stats.py`.
"""

import collections
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs"
L4 = "exec_feedback-empty-hints-schema-rows0-r2"
L1 = "exec_feedback-always-review-r2"
SFT = "-sft1022-with-descriptions"

dev = {r["id"]: r for r in json.load(open(ROOT / "data/vibird/vibird_dev.json"))}
train = {r["id"]: r for r in json.load(open(ROOT / "data/vibird/vibird_train.json"))}
splits = json.load(open(ROOT / "splits/vibird_train.json"))["subsets"]
tune_ids = set(splits["tune"])


def jl(p):
    return [json.loads(x) for x in open(p) if x.strip()]


def run(lang, model, method, split="vibird-dev"):
    d = OUT / f"{split}-{lang}" / model / method
    res = {r["id"]: r for r in jl(d / "results.jsonl")}
    pred = {r["id"]: r for r in jl(d / "predictions.jsonl")}
    att = collections.defaultdict(dict)
    if (d / "attempts.jsonl").exists():
        for a in jl(d / "attempts.jsonl"):
            att[a["id"]][a["attempt"]] = a
    return res, pred, att


def bucket(a):
    if a["correct"]:
        return "correct"
    s = a["status"]
    return {"error": "error", "timeout": "error", "empty": "empty", "null": "empty"}.get(s, "ok_wrong")


print("=== A. Thành phần lỗi ở lần thử đầu và sau L4 (dev, vi) ===")
rows = {"Qwen (A)": ("vi", "qwen2.5-coder-7b", L4), "Gemma (A)": ("vi", "gemma-4-e4b", L4),
        "SFT (B)": ("vi", "qwen2.5-coder-7b", L4 + SFT),
        "Qwen en (A)": ("en", "qwen2.5-coder-7b", L4), "Gemma en (A)": ("en", "gemma-4-e4b", L4)}
first_bucket = {}
for name, (lang, m, meth) in rows.items():
    res, pred, att = run(lang, m, meth)
    fb = {i: bucket(att[i][0]) for i in res}
    first_bucket[name] = fb
    c = collections.Counter(fb.values())
    fixed = collections.Counter(fb[i] for i in res if res[i]["correct"] and fb[i] != "correct")
    broke = sum(1 for i in res if fb[i] == "correct" and not res[i]["correct"])
    n = len(res)
    ceiling = (n - c["ok_wrong"]) / n * 100
    final = sum(r["correct"] for r in res.values())
    print(f"{name:13s} first: correct {c['correct']}, error {c['error']}, empty {c['empty']}, ok_wrong {c['ok_wrong']}"
          f" | fixed by L4: {dict(fixed)} broke {broke} | final {final} ({final/n*100:.2f}) | "
          f"ceiling {ceiling:.2f} | share of triggerable wrong fixed {sum(fixed.values())/(c['error']+c['empty'])*100:.1f}%")
    # 'Broken by design': first attempt correct but triggered (empty/null correct gold)
    risk = [i for i in res if att[i][0]["correct"] and att[i][0]["status"] in ("empty", "null", "error", "timeout")]
    print(f"   first attempt correct but triggered: {len(risk)}; kept correct: {sum(res[i]['correct'] for i in risk)}")

print("\n=== A2. Khoảng cách Việt–Anh: câu đúng ở en nhưng sai ở vi, theo trạng thái lần thử đầu bản vi ===")
for m, a, b in (("Qwen", "Qwen (A)", "Qwen en (A)"), ("Gemma", "Gemma (A)", "Gemma en (A)")):
    vi, en = first_bucket[a], first_bucket[b]
    only_en = [i for i in vi if en[i] == "correct" and vi[i] != "correct"]
    only_vi = [i for i in vi if vi[i] == "correct" and en[i] != "correct"]
    print(f"{m} L0: en-only correct {len(only_en)} -> vi status {dict(collections.Counter(vi[i] for i in only_en))};"
          f" vi-only correct {len(only_vi)}")
    resv, _, _ = run("vi", "qwen2.5-coder-7b" if m == "Qwen" else "gemma-4-e4b", L4)
    rese, _, _ = run("en", "qwen2.5-coder-7b" if m == "Qwen" else "gemma-4-e4b", L4)
    oe = [i for i in resv if rese[i]["correct"] and not resv[i]["correct"]]
    ov = [i for i in resv if resv[i]["correct"] and not rese[i]["correct"]]
    print(f"   L4: en-only {len(oe)} (vi first status {dict(collections.Counter(vi[i] for i in oe))}), vi-only {len(ov)}")

print("\n=== B. Chuỗi tiếng Việt trong SQL ===")
VI = re.compile(r"[ăâđêôơưàảãạằẳẵặầẩẫậèẻẽẹềểễệìỉĩịòỏõọồổỗộờởỡợùủũụừửữựỳỷỹỵấắếốớứ]", re.I)
LIT = re.compile(r"'((?:[^']|'')*)'")


def vi_lits(sql):
    return [s for s in LIT.findall(sql or "") if VI.search(s)]


def context(sql, lit):
    k = sql.find("'" + lit + "'")
    before = sql[max(0, k - 40):k].upper()
    if re.search(r"(THEN|ELSE)\s*$", before) or re.search(r"\bAS\s*$", before):
        return "output"
    if re.search(r"(=|<>|!=|LIKE|IN\s*\(|,)\s*$", before):
        return "filter"
    return "other"


for name, (lang, m, meth) in list(rows.items())[:3]:
    res, pred, att = run(lang, m, meth)
    sel = {i: p for i, p in pred.items() if vi_lits(p["sql_initial"])}
    ctx = collections.Counter()
    in_evid = 0
    examples = []
    for i, p in sel.items():
        lits = vi_lits(p["sql_initial"])
        cs = {context(p["sql_initial"], s) for s in lits}
        ctx["filter" if "filter" in cs else ("output" if "output" in cs else "other")] += 1
        ev = (dev[i]["evidence_vi"] or "") + " " + (dev[i]["question_vi"] or "")
        if any(s.strip("%").lower() in ev.lower() for s in lits):
            in_evid += 1
        if len(examples) < 6:
            examples.append((i, lits[:2], att[i][0]["status"]))
    trig = sum(1 for i in sel if att[i][0]["status"] != "ok")
    still = sum(1 for i in sel if vi_lits(pred[i]["sql"]))
    corr0 = sum(1 for i in sel if att[i][0]["correct"])
    corr = sum(1 for i in sel if res[i]["correct"])
    print(f"{name}: {len(sel)} câu ({len(sel)/len(pred)*100:.1f}%) | context {dict(ctx)} | literal có trong câu hỏi/evidence vi: {in_evid}"
          f" | first status != ok (kích hoạt): {trig} | còn chuỗi Việt sau L4: {still} | đúng L0 {corr0} → L4 {corr}")
    for e in examples:
        print("    ", e)
    # what fraction of these are correct in the English run
    if lang == "vi" and "SFT" not in name:
        rese, prede, atte = run("en", m, meth)
        print(f"    cùng câu ở bản en: đúng L0 {sum(atte[i][0]['correct'] for i in sel)}, đúng L4 {sum(rese[i]['correct'] for i in sel)}")

print("\n=== C. Độ tin cậy của tune ===")
for m in ("qwen2.5-coder-7b", "gemma-4-e4b"):
    rt, _, _ = run("vi", m, "zero_shot", split="vibird-train.tune")
    rt = {i: r for i, r in rt.items() if i in tune_ids}
    rd, _, _ = run("vi", m, "zero_shot")
    print(m, f"tune ZS {sum(r['correct'] for r in rt.values())/len(rt)*100:.2f} (n={len(rt)}) | dev ZS {sum(r['correct'] for r in rd.values())/len(rd)*100:.2f}")
q_t, _, _ = run("vi", "qwen2.5-coder-7b", "zero_shot", split="vibird-train.tune")
g_t, _, _ = run("vi", "gemma-4-e4b", "zero_shot", split="vibird-train.tune")
ids = sorted(tune_ids)
by_db = collections.defaultdict(list)
for i in ids:
    by_db[train[i]["db_id"]].append(i)
print("tune DBs:", {d: len(v) for d, v in by_db.items()})
for d, v in by_db.items():
    print(f"   {d:28s} n={len(v):3d} Qwen {sum(q_t[i]['correct'] for i in v)/len(v)*100:5.1f} Gemma {sum(g_t[i]['correct'] for i in v)/len(v)*100:5.1f}")
rng = random.Random(0)
dbs = list(by_db)
wins = 0
B = 10000
for _ in range(B):
    samp = [rng.choice(dbs) for _ in dbs]
    qi = [i for d in samp for i in by_db[d]]
    wins += sum(q_t[i]["correct"] for i in qi) > sum(g_t[i]["correct"] for i in qi)
print(f"cluster bootstrap over tune DBs: P(Qwen > Gemma) = {wins/B:.3f}")
q_d, _, _ = run("vi", "qwen2.5-coder-7b", "zero_shot")
g_d, _, _ = run("vi", "gemma-4-e4b", "zero_shot")
dbd = collections.defaultdict(list)
for i in q_d:
    dbd[dev[i]["db_id"]].append(i)
gw = 0
for d, v in sorted(dbd.items()):
    q = sum(q_d[i]["correct"] for i in v) / len(v) * 100
    g = sum(g_d[i]["correct"] for i in v) / len(v) * 100
    gw += g > q
    print(f"   dev {d:28s} n={len(v):3d} Qwen {q:5.1f} Gemma {g:5.1f}")
print("dev DBs where Gemma > Qwen:", gw, "/", len(dbd))


def complexity(sql):
    s = sql.upper()
    return len(sql), s.count(" JOIN "), s.count("SELECT") - 1


for name, ex in (("tune", [train[i] for i in ids]), ("dev", list(dev.values()))):
    c = [complexity(e["SQL"]) for e in ex]
    print(f"{name}: gold SQL len {sum(x[0] for x in c)/len(c):.0f} ký tự, JOIN/câu {sum(x[1] for x in c)/len(c):.2f},"
          f" có truy vấn lồng {sum(x[2]>0 for x in c)/len(c)*100:.1f}%, có evidence {sum(bool(e.get('evidence')) for e in ex)/len(ex)*100:.1f}%")
    print("   sql_class:", dict(collections.Counter(e["sql_class"] for e in ex).most_common()))

print("\n=== D. L1 (tự xem lại mọi câu): ai đổi SQL, đổi thì sao ===")
for name, (lang, m, meth) in (("Qwen (A)", ("vi", "qwen2.5-coder-7b", L1)), ("Gemma (A)", ("vi", "gemma-4-e4b", L1)),
                              ("SFT (B)", ("vi", "qwen2.5-coder-7b", L1 + SFT))):
    res, pred, att = run(lang, m, meth)
    changed = [i for i in res if pred[i]["sql"].strip() != pred[i]["sql_initial"].strip()]
    fb = {i: bucket(att[i][0]) for i in res}
    fixed = collections.Counter(fb[i] for i in changed if res[i]["correct"] and fb[i] != "correct")
    broke = [i for i in changed if fb[i] == "correct" and not res[i]["correct"]]
    broke_status = collections.Counter(("error" if not res[i]["pred_executable"] else "runs") for i in broke)
    print(f"{name}: changed {len(changed)}/{len(res)} ({len(changed)/len(res)*100:.1f}%) | fixed by first status {dict(fixed)}"
          f" | broke {len(broke)} -> {dict(broke_status)} | changed-among-correct {sum(fb[i]=='correct' for i in changed)}"
          f" of {sum(v=='correct' for v in fb.values())}")
