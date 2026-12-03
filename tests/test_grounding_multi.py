import sys
sys.path.insert(0, "src")
from grounding import validate
from metadata import META

CH = [(1, "eligibility.md", "The total EMI burden, including the new loan, must not exceed 50 percent of net monthly income."),
      (2, "prepayment.md", "Foreclosure is allowed after 12 EMIs.")]
q = "What is the cap on EMI burden for a new loan, and how many EMIs must be paid before foreclosure for a personal loan?"
o = validate({"abstain": False, "citations": [1],
              "answer": "The EMI burden must not exceed 50 percent of net monthly income, and foreclosure is allowed after 12 EMIs."},
             q, CH, META)
print("PASS" if (not o["abstain"] and o["citations"] == [1, 2]) else "FAIL", o)
