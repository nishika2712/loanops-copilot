import os, json, re
from src.retrieval import Retriever
from src.answer import answer, PROVIDER, MODEL
from src.grounding import numbers

norm = lambda s: re.sub(r"\s+", " ", s).lower()
words = lambda s: {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 3}
qs = [json.loads(l) for l in open("data/eval/heldout.jsonl")]
r = Retriever()
c = dict(correct=0, wrong=0, false_abs=0, abs_ok=0, abs_miss=0, cite_ok=0, answered=0)
rows = []
for q in qs:
    o = answer(r, q["question"])
    gold = " ".join(q["gold_phrases"])
    if not gold:
        ok = o["abstain"]
        c["abs_ok" if ok else "abs_miss"] += 1
        tag = "PASS abstain" if ok else "FAIL answered an unanswerable question"
    elif o["abstain"]:
        c["false_abs"] += 1
        tag = f"FAIL abstained ({o.get('reason')})"
    else:
        gn = numbers(gold)
        if gn:
            ok = gn <= numbers(o["answer"])
        else:
            gw = words(gold)
            ok = len(gw & words(o["answer"])) >= 0.6 * len(gw)
        c["correct" if ok else "wrong"] += 1
        c["answered"] += 1
        cited = norm(" ".join(o["cited_text"]))
        c["cite_ok"] += all(norm(p) in cited for p in q["gold_phrases"])
        tag = "PASS" if ok else "CHECK (proxy says wrong)"
    shown = "ABSTAIN" if o["abstain"] else o["answer"][:110]
    print(f"{q['id']} {tag} | {q['question'][:60]} -> {shown}")
    rows.append({"id": q["id"], "tag": tag, "answer": o["answer"], "abstain": o["abstain"],
                 "reason": o.get("reason"), "sources": o["sources"]})

print(f"\n[{PROVIDER}/{MODEL}] held-out, run once")
print(f"correct {c['correct']}, wrong/check {c['wrong']}, false abstentions {c['false_abs']}, "
      f"unanswerable abstained {c['abs_ok']}/{c['abs_ok'] + c['abs_miss']}, "
      f"citation support {c['cite_ok']}/{c['answered']}")
out = f"data/eval/answers_heldout_{MODEL.replace(':', '-')}.jsonl"
open(out, "w").write("\n".join(json.dumps(x) for x in rows) + "\n")
print("saved", out)
r.pool.close()
