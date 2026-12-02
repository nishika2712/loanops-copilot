# Failure cases

1. Q11 / Q19 (retrieval near-tie): gold chunk ranked 2nd behind a plausible but wrong chunk. Fixed at K=3. Cause: cross-encoder prefers topical overlap over the answering sentence.
2. Q22 (wrong-document answer): 65 days overdue answered from the grievance policy. Confident and wrong. Should have used collections (SMA-2) or abstained.
3. Q19 (answer step): said "after 6 EMIs" (part prepayment) instead of 12 (foreclosure). Similar-sounding rules in the same chunk.
4. Q23 (reasoning): said the applicant qualifies despite 6 months experience vs a 1-year minimum. Right chunk, wrong conclusion.
5. Hybrid + filter anomaly: filter lowered hybrid accuracy; cause unverified.
(add: Q58 "Not specified" instead of abstaining; multi-fact questions that cannot pass at K=1)
