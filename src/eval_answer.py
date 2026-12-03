import os, json, re, time
from src.retrieval import Retriever
from src.answer import answer, PROVIDER, MODEL

norm = lambda s: re.sub(r"\s+", " ", s).lower()
FILE = os.getenv("EVAL_FILE", "data/eval/questions.jsonl")
OUT = os.getenv("OUT", "data/eval/answers_dev.jsonl")
qs = [json.loads(l) for l in open(FILE)]
r = Retriever()

rows, lat = [], []
for q in qs:
    t0 = time.perf_counter()
    out = answer(r, q["question"])
    lat.append((time.perf_counter() - t0) * 1000)
    rows.append((q, out))

un = [(q, o) for q, o in rows if not q["gold_phrases"]]
an = [(q, o) for q, o in rows if q["gold_phrases"]]
abstain_ok = sum(o["abstain"] for q, o in un)
false_abs = sum(o["abstain"] for q, o in an)
answered = [(q, o) for q, o in an if not o["abstain"]]
cite_ok = sum(
    all(norm(p) in norm(" ".join(o["cited_text"])) for p in q["gold_phrases"])
    for q, o in answered
)
parse_err = sum(1 for q, o in rows if o.get("parse_error"))
lat.sort()

print(f"\nModel: {PROVIDER}/{MODEL}   file: {FILE}")
print(f"Abstained correctly on unanswerable: {abstain_ok}/{len(un)}")
print(f"False abstentions on answerable    : {false_abs}/{len(an)}")
print(f"Citation support (gold in cited)   : {cite_ok}/{len(answered)}")
print(f"JSON parse errors                  : {parse_err}")
print(f"Latency p50={lat[len(lat)//2]:.0f}ms p95={lat[int(0.95*(len(lat)-1))]:.0f}ms")

with open(OUT, "w") as f:
    for q, o in rows:
        f.write(json.dumps({"id": q["id"], "question": q["question"], "gold_answer": q.get("gold_answer"),
                            "abstain": o["abstain"], "answer": o["answer"], "sources": o["sources"], "reason": o.get("reason"), "raw": (o.get("raw") or "")[:300]}) + "\n")
print("Saved answers to", OUT)
r.pool.close()
