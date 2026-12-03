# Experiments

Rule: tune on the dev set (data/eval/questions.jsonl, 53 answerable). Held-out set (data/eval/heldout.jsonl, 22 answerable) is run once per stage.

## 1. Chunking (3-doc corpus, vector search)
Hypothesis: smaller chunks reduce embedding dilution and improve retrieval.

| Chunker | Hit@1 | Full@1 |
|---|---|---|
| Fixed 400/80 | 0.769 | 0.692 |
| Paragraph | 0.808 | 0.731 |
| One line per chunk | 0.654 | 0.615 |

Result: REJECTED. One-line chunks lost context and scored worst. Differences between the other two are one question each (n=26), so no chunker was declared a winner.

## 2. Chunking (10-doc corpus with near-duplicates)

| Chunker | Hit@1 | Hit@5 |
|---|---|---|
| Fixed | 0.679 | 0.943 |
| Paragraph | 0.660 | 0.962 |
| Line | 0.604 | 0.906 |

Result: still no clear winner. Hit@5 is high, Hit@1 is low, so the problem is ranking, not recall. Paragraph chunking kept as default.

## 3. Retrieval modes (dev, K=1, n=53)

| Mode | Hit@1 | Full@1 | MRR |
|---|---|---|---|
| Vector | 0.660 | 0.604 | 0.660 |
| BM25 | 0.698 | 0.660 | 0.698 |
| Hybrid (RRF) | 0.811 | 0.774 | 0.811 |
| Hybrid + cross-encoder rerank | 0.887 | 0.830 | 0.887 |
| Rerank + metadata filter | 0.925 | 0.868 | 0.925 |

Rerank latency: p50 ~23 ms, p95 ~36 ms.

## 4. Held-out generalization (K=1, n=22)

| Mode | Hit@1 | Full@1 |
|---|---|---|
| Vector | 0.773 | 0.727 |
| Hybrid | 0.773 | 0.773 |
| Rerank | 0.909 | 0.864 |
| Rerank + filter | 1.000 | 0.955 |

Findings:
- Reranker gain replicated. Hybrid gain did NOT replicate (tied with vector on Hit@1).
- Held-out set is easier than dev and small (one question = 4.5 points).
- The metadata filter only fires when the query names the loan type or an old version. Held-out questions were written knowing the filter rules, so its gain is optimistic.

## 5. Unexplained result
Metadata filter on hybrid-only search: Hit@1 0.811 -> 0.736 (lost 6 questions, gained 2). Cause not verified. Hypothesis: RRF scores shift unpredictably when candidates are removed.

## 6. Answer step (dev)
(fill in: llama3.2 v1 baseline, v2 prompt, llama3.1:8b; use src/score_answers.py)

## 6. Answer step (dev, llama3.2, rerank + filter, top 3 chunks)

| Config | Correct (proxy) | Wrong answer shipped | Wrong answer blocked | Correct answer blocked | Unanswerable abstained |
|---|---|---|---|---|---|
| Prompt v2, no guards | ~42/53 (manual estimate) | - | - | - | 4/5 |
| + scope guard + numeric grounding (single chunk) | 43/53 | - | - | 5 false abstentions | 5/5 |
| + multi-chunk grounding | 45/53 | 6 | 2 | 0 | 5/5 |
| Prompt v3 (answer both loan types when unspecified) | 44/53 | 6 | 1 | 2 | 5/5 |

Findings:
- Prompt v3 REJECTED: 3B model ignored the rule ("minimum credit score" still answers 750 only); net change within noise (one question = 1.9 points).
- Numeric grounding catches numbers absent from the source. It cannot catch wrong-but-present values (Q19, Q54: "6 EMIs" from the part-prepayment rule) or wrong-document answers (Q22) or reasoning errors (Q23). These are the 6 shipped wrong answers.
- Single-chunk grounding blocked correct multi-fact answers (Q22/Q25/Q26) until recovery was allowed to span chunks.
- Scope guard abstains on unsupported products before the LLM (no tokens, no latency).

## 7. Model comparison (dev, prompt v2, guards on)

| Model | Correct (proxy) | Wrong shipped | Wrong blocked | Latency p50/p95 | Regression |
|---|---|---|---|---|---|
| llama3.2 (3B) | 45/53 | 6 | 2 | 1.2s / 2.0s | 7/8 |
| llama3.1 (8B) | 49/53 | 3 | 1 | 2.9s / 4.5s | 8/8 |

Findings:
- Re-reading raw outputs: 4 of the 5 "correct answers blocked" under the 3B model contained an INVENTED derived amount (e.g. "INR 9,000 (3 times the EMI)", "INR 5 lakh") and the numeric guard was right to block them. New hallucination class: invented derived amounts.
- Q40 ("No" instead of 4 percent) shipped wrong: answers without numbers cannot be checked by numeric grounding.
- 8B follows "answer for both loan types" unprompted; 3B did not even with an explicit rule (prompt v3 rejected).
- Proxy scorer caveat: regex key-fact checks; one question = 1.9 points; single run at temperature 0.

## 8. Held-out answer eval (llama3.1:8b, prompt v2, guards), run once BEFORE the fixes below
Auto proxy: 18 correct, 3 flagged, 1 false abstention, unanswerable 3/4. After reading the 3 flagged answers: Q107 and Q110 correct (proxy missed wording), Q104 correct core with an unsupported added claim.
Totals: 20 correct, 1 correct-with-embellishment (Q104), 1 false abstention (Q101), 1 unanswerable answered (Q126).
Dev (proxy 49/53 = 0.925) and held-out (manual, 20/22) are not directly comparable but are consistent.

Bugs found on held-out, fixed afterwards (held-out NOT re-run for reporting; covered by unit test + regression set):
- Q101: unit extraction attached "years" only to the last number of "between 23 and 65 years", blocking the correct answer "23 years". Fixed with range expansion.
- Q126: soft-abstain list missed "does not mention". Broadened.
- Q104 (unsupported embellishment, no numbers to check): open issue, kept in regression as a known failure.
