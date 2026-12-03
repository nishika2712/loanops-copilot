# LoanOps Copilot

A RAG assistant that answers loan-policy questions from a small synthetic corpus, cites its sources, and abstains when the documents do not cover the question. The project is built around an evaluation harness: each design choice below was measured, and negative results are reported.

> **Scope and honesty note.** 10 synthetic policy documents (personal vs home loans, collections policy v1 vs v2). Eval sets are small (53 dev, 22 held-out questions), so treat the numbers as development evidence, not benchmarks.

## Architecture

```
question
  -> scope guard (unsupported products abstain before any LLM call)
  -> metadata filter (loan type, current vs superseded document)
  -> vector search (pgvector, all-MiniLM-L6-v2) + BM25 -> reciprocal rank fusion
  -> cross-encoder rerank -> top 3 chunks
  -> LLM (Ollama, llama3.1:8b by default) -> JSON {abstain, answer, citations}
  -> validation: citation indices, numeric/unit grounding with citation recovery,
     loan-type match, soft-abstain phrase detection (fail closed)
  -> FastAPI /ask -> Next.js chat UI
```

## Results

**Retrieval (chunk-level, K=1, paragraph chunking).** Hit@1 = a retrieved chunk contains the gold phrase; Full@1 = all gold phrases found.

| Mode | Dev Hit@1 / Full@1 (n=53) | Held-out Hit@1 / Full@1 (n=22) |
|---|---|---|
| Vector only | 0.660 / 0.604 | 0.773 / 0.727 |
| BM25 only | 0.698 / 0.660 | not run |
| Hybrid (RRF) | 0.811 / 0.774 | 0.773 / 0.773 |
| Hybrid + cross-encoder rerank | 0.887 / 0.830 | 0.909 / 0.864 |
| Rerank + metadata filter | **0.925 / 0.868** | **1.000 / 0.955** |

At K=3, rerank + filter reaches Hit@3 0.981 (dev) and 1.000 (held-out). Retrieval latency with reranking: p50 about 23 ms, p95 about 36 ms.

**Answer step (dev, n=53, all guards on).**

| Model | Correct (key-fact proxy) | Wrong answers shipped | p50 / p95 latency | Regression set |
|---|---|---|---|---|
| llama3.2 (3B) | 45 | 6 | 1.2 s / 2.0 s | 7/8 |
| llama3.1 (8B) | 49 | 3 | about 3 s / about 4.5-5 s | 8/8 (10/11 with later cases) |

**Held-out answer step (8B, run once).** After manual review of the 22 answerable questions: 20 correct, 1 correct with an unsupported extra claim, 1 false abstention. Unanswerable: 3 of 4 abstained. Two bugs found on this run were fixed afterwards and the held-out set was not re-run for reporting; they are covered by unit tests and the regression set.

## How it was measured

- **Dev set** (53 answerable + 5 unanswerable): used for tuning.
- **Held-out set** (22 + 4): written before retrieval was run on it; retrieval and answer steps each run once.
- **Regression set** (11): every bug found by hand becomes a permanent case (`data/eval/regression.jsonl`).
- **Unit tests** for the guards run without an LLM (`tests/`).
- Metrics: Hit@K, Full@K, MRR (gold-phrase based); answer correctness by regex key facts (dev) and manual review (held-out); an error taxonomy that separates wrong answers shipped, wrong answers blocked and correct answers blocked.

## Experiments, including what did not work

- **Chunking hypothesis rejected.** "Smaller chunks reduce dilution" was tested with fixed, paragraph and one-line chunkers. One line per chunk scored worst; the other two were within noise. Paragraph chunking kept.
- **Corpus difficulty matters.** Hit@3 was 1.000 on 3 documents and the test could not fail. Adding near-duplicates (home vs personal, v1 vs v2) dropped Hit@1 to about 0.66 and made the experiments meaningful.
- **Reranker generalised, hybrid did not.** Hybrid gained 15 points on dev but tied vector on held-out; the cross-encoder gain held on both.
- **Metadata filter helped rerank (+4 points on dev) but hurt hybrid-only search.** The cause is unverified.
- **Prompt v3 ("answer for both loan types when unspecified") rejected.** The 3B model ignored it; the 8B model followed the behaviour without it.
- **My own guards had bugs.** The first numeric validator wrongly blocked 5 correct multi-fact answers (fixed with multi-chunk recovery) and later one correct answer because "between 23 and 65 years" supported only "65 years" (fixed with range expansion).

## Failure modes

1. **Wrong value from the right document** (Q19, 3B): "6 EMIs" (part prepayment) returned for foreclosure (12 EMIs). The value exists in the source, so numeric grounding cannot catch it.
2. **Wrong document, confident answer** (Q22, 8B): "65 days overdue" answered from the grievance policy.
3. **Reasoning error** (Q23, 3B): an applicant with 6 months of experience declared eligible despite a 1-year minimum.
4. **Unsupported embellishment** (Q104): "manual review" plus an invented "eligible ... floating interest rate". There are no numbers to check, so the guard cannot see it. Open issue.
5. **Invented derived amounts** (Q18, Q38): "INR 9,000 (3 times the EMI)". Caught by numeric grounding.
6. **Missing fact reported as absent** (Q53, 8B): claimed no home loan minimum credit score exists (it is 750). Possibly retrieval depth (top 3 chunks); not yet tested.
7. **Abstention by phrase list is brittle** (Q126): "the policy does not mention ..." slipped past until the list was broadened.

## Design trade-offs

- **Hybrid + rerank over vector only:** the right chunk was usually retrieved but ranked second; reranking fixed ordering at about 20 ms cost.
- **Deterministic guards over LLM self-checks:** fast, testable without a model, free. The cost is that they check numbers and product scope only, not meaning.
- **Fail closed:** invalid JSON, missing citations and ungrounded numbers all abstain. This trades some coverage for fewer confident errors, which suits a lender.
- **Scope guard before the LLM:** unsupported products ("gold loans", "loan against property") abstain without a model call, saving latency and tokens. The guard is rule-based and may refuse unusual phrasings; it fires on 0 of the answerable questions in both eval sets.
- **Local models:** free and private, but 8B costs about 2.5x the latency of 3B for fewer shipped errors.

## What breaks at 10x traffic

- The LLM is the bottleneck: about 3 s per request on one local process. A 10-request concurrent test succeeded 10/10 at about 7.3 s average and 0.76 requests/s (single run, local model: [fill in which]).
- The embedding and cross-encoder models run behind a lock, so inference is serialised.
- BM25 is rebuilt in memory at startup: fine for 19 chunks, not for 100k.
- No caching, authentication or rate limiting.

## Not implemented

JWT/RBAC, semantic cache, OpenTelemetry tracing, RAGAS-style faithfulness scoring, cost per answer (local models), cloud deployment, SQL or multi-agent workflows. Faithfulness is only approximated by numeric grounding and a manual error taxonomy.

## Run it

```bash
docker run --name pgvec -e POSTGRES_PASSWORD=dev -p 5432:5432 -d pgvector/pgvector:pg16
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.1:8b
CHUNKER=paragraph python src/ingest.py
uvicorn src.api:app --port 8000
# frontend
cd frontend && npm install && echo 'NEXT_PUBLIC_API_URL=http://127.0.0.1:8000' > .env.local && npm run dev
```

Evaluate:

```bash
python tests/test_grounding.py
FILTER=1 MODE=rerank K=1 python -m src.eval_chunk
python -m src.eval_answer
python -m src.eval_regression
```

Experiment log: `docs/EXPERIMENTS.md`. Failure cases: `docs/FAILURES.md`.
