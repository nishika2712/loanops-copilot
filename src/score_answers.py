import json, re, os
from src.labels import MUST

F = os.getenv("ANS", "data/eval/answers_dev.jsonl")
SOFT = re.compile(r"not specified|not mentioned|not provided|cannot find|can't find|no information|not stated", re.I)
rows = [json.loads(l) for l in open(F)]
ok, tot, bad = 0, 0, []
strict = soft = un = 0
for r in rows:
    if r["id"] in MUST:
        tot += 1
        if not r["abstain"] and re.search(MUST[r["id"]], r["answer"], re.I | re.S):
            ok += 1
        else:
            bad.append(r)
    else:
        un += 1
        if r["abstain"]:
            strict += 1
        elif SOFT.search(r["answer"]):
            soft += 1
print(f"\n{F}")
print(f"Answer correctness (key-fact proxy): {ok}/{tot} = {ok/tot:.3f}")
print(f"Unanswerable: {strict}/{un} abstained properly, {soft} soft ('not specified') without flag")
for r in bad:
    print(f"  Q{r['id']}: {r['question'][:70]}\n     got: {('ABSTAIN' if r['abstain'] else r['answer'])[:120]}")
