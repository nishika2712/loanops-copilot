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
        ok = bool(not o["abstain"] and re.search(t["pattern"], o["answer"], re.I | re.S)
                  and t["source"] in o["sources"]
                  and not (t.get("forbid") and re.search(t["forbid"], o["answer"], re.I)))
    bad += 0 if ok else 1
    got = "ABSTAIN" if o["abstain"] else o["answer"][:90]
    print("PASS" if ok else "FAIL", "|", t["q"][:70], "->", got, "|", o.get("reason"))
print(f"\n{bad} failing")
r.pool.close()
