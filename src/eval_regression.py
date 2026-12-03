import json, re
from src.retrieval import Retriever
from src.answer import answer

r = Retriever()
bad = 0
for line in open("data/eval/regression.jsonl"):
    t = json.loads(line)
    o = answer(r, t["q"])
    if t["expect"] == "abstain":
        ok = o["abstain"]
    else:
        ok = (not o["abstain"] and re.search(t["pattern"], o["answer"], re.I | re.S)
              and t["source"] in o["sources"])
    bad += 0 if ok else 1
    got = "ABSTAIN" if o["abstain"] else o["answer"][:70]
    print("PASS" if ok else "FAIL", "|", t["q"], "->", got, "|", o.get("sources"), "|", o.get("reason"))
print(f"\n{bad} failing")
r.pool.close()
