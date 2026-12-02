import os, time, json, threading
from fastapi import FastAPI
from pydantic import BaseModel, Field
from retrieval import Retriever
from answer import answer, PROVIDER, MODEL

app = FastAPI(title="LoanOps Copilot")
retriever = Retriever()
lock = threading.Lock()          # one DB connection, so serialize requests for now
LOG = "data/logs/requests.jsonl"
os.makedirs("data/logs", exist_ok=True)

class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)

@app.get("/health")
def health():
    return {"status": "ok", "model": f"{PROVIDER}/{MODEL}"}

@app.post("/ask")
def ask(body: Ask):
    t0 = time.perf_counter()
    with lock:
        out = answer(retriever, body.question)
    ms = round((time.perf_counter() - t0) * 1000)
    resp = {
        "question": body.question,
        "abstain": out["abstain"],
        "answer": out["answer"],
        "sources": list(dict.fromkeys(out["sources"])),
        "latency_ms": ms,
        "model": f"{PROVIDER}/{MODEL}",
    }
    with open(LOG, "a") as f:
        f.write(json.dumps({**resp, "tokens": out["tokens"]}) + "\n")
    return resp
