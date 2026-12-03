# Failure cases

1. Q11 / Q19 (retrieval near-tie): gold chunk ranked 2nd behind a plausible but wrong chunk. Fixed at K=3. Cause: cross-encoder prefers topical overlap over the answering sentence.
2. Q22 (wrong-document answer): 65 days overdue answered from the grievance policy. Confident and wrong. Should have used collections (SMA-2) or abstained.
3. Q19 (answer step): said "after 6 EMIs" (part prepayment) instead of 12 (foreclosure). Similar-sounding rules in the same chunk.
4. Q23 (reasoning): said the applicant qualifies despite 6 months experience vs a 1-year minimum. Right chunk, wrong conclusion.
5. Hybrid + filter anomaly: filter lowered hybrid accuracy; cause unverified.
(add: Q58 "Not specified" instead of abstaining; multi-fact questions that cannot pass at K=1)

6. Q101 (held-out, validator bug): correct answer blocked because "between 23 and 65 years" supported only "65 years". Lesson: my own guard produced the false abstention; a guard needs tests on real source phrasing.
7. Q126 (held-out): unanswerable question answered with "the policy does not mention ..." Lesson: phrase-list abstention is brittle.
8. Q104 (held-out): "manual review" plus an invented "eligible ... floating interest rate". Numeric grounding cannot detect claims without numbers.
9. Q22 (dev, 8B): "65 days overdue" answered from the grievance policy (wrong document, confident).
10. Q53 (dev, 8B): said no home loan minimum credit score is specified; it is 750. Possible retrieval-depth issue (top 3 chunks).
