import json, os, re
from src.labels import MUST

F = os.getenv("ANS", "data/eval/answers_dev.jsonl")
rows = [json.loads(l) for l in open(F)]
B = {k: [] for k in ["correct", "wrong_answer_shipped", "wrong_answer_blocked",
                     "correct_answer_blocked", "model_refused"]}
for r in rows:
    i = r["id"]
    if i not in MUST:
        continue
    pat = MUST[i]
    if not r["abstain"]:
        k = "correct" if re.search(pat, r["answer"], re.I | re.S) else "wrong_answer_shipped"
    else:
        raw = r.get("raw") or ""
        try:
            ans = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)).get("answer", "")
        except Exception:
            ans = raw
        if r.get("reason") == "model_abstain" or not str(ans).strip():
            k = "model_refused"
        elif re.search(pat, str(ans), re.I | re.S):
            k = "correct_answer_blocked"
        else:
            k = "wrong_answer_blocked"
    B[k].append((i, r.get("reason")))
print(F)
for k, v in B.items():
    print(f"{k:24s} {len(v):3d}  {[x[0] for x in v] if k != 'correct' else ''}")
for k in ("wrong_answer_shipped", "wrong_answer_blocked", "correct_answer_blocked", "model_refused"):
    for i, reason in B[k]:
        q = next(r["question"] for r in rows if r["id"] == i)
        print(f"  [{k}] Q{i} ({reason}): {q[:80]}")
