
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .retrieval import Retriever
from .answer import answer, PROVIDER, MODEL


# ----------------------------
# Application configuration
# ----------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_DIR / "data" / "logs"
LOG_FILE = LOG_DIR / "requests.jsonl"

LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("loanops-api")


# ----------------------------
# Application lifecycle
# ----------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    retriever = Retriever()
    app.state.retriever = retriever

    logger.info("LoanOps Copilot started")

    try:
        yield
    finally:
        retriever.pool.close()
        logger.info("Database connection pool closed")


app = FastAPI(
    title="LoanOps Copilot",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------
# Request schema
# ----------------------------

class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)


# ----------------------------
# Logging helper
# ----------------------------

def write_log(record):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError:
        logger.exception("Could not write request log")


# ----------------------------
# Health endpoint
# ----------------------------

@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": f"{PROVIDER}/{MODEL}"
    }


# ----------------------------
# Ask endpoint
# ----------------------------

@app.post("/ask")
def ask(body: Ask, request: Request):
    t0 = time.perf_counter()
    retriever = request.app.state.retriever

    try:
        # No global lock: each vector query borrows
        # its own connection from the connection pool.
        out = answer(retriever, body.question)

        ms = round((time.perf_counter() - t0) * 1000)

        resp = {
            "question": body.question,
            "abstain": out["abstain"],
            "answer": out["answer"],
            "reason": out.get("reason"),
            "sources": list(dict.fromkeys(out["sources"])),
            "latency_ms": ms,
            "model": f"{PROVIDER}/{MODEL}",
        }

        write_log({
            **resp,
            "tokens": out["tokens"]
        })

        return resp

    except Exception:
        ms = round((time.perf_counter() - t0) * 1000)

        logger.exception("Failed to process /ask request")

        write_log({
            "question": body.question,
            "status": "error",
            "latency_ms": ms,
            "model": f"{PROVIDER}/{MODEL}"
        })

        raise HTTPException(
            status_code=500,
            detail="Unable to process your question. Please try again."
        )


# ----------------------------
# Readiness endpoint
# ----------------------------

@app.get("/ready")
def ready(request: Request):
    retriever = request.app.state.retriever

    try:
        with retriever.pool.connection() as conn:
            conn.execute("SELECT 1").fetchone()

        return {
            "status": "ready",
            "database": "connected"
        }

    except Exception:
        logger.exception("Database health check failed")

        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "unavailable"
            }
        )
