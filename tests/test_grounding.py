import sys, json, os
sys.path.insert(0, "src")
from grounding import scope_guard, validate
from metadata import META

fails = 0
def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1

# ---- scope guard ----
for q in ["Does the bank offer gold loans?",
          "What is the maximum amount for an underwater property loan?",
          "Can I get a loan against my property?",
          "What is the minimum credit score for a car loan?"]:
    check("guard fires: " + q, scope_guard(q) is not None)
for q in ["What is the minimum credit score for a home loan?",
          "What is the longest period I can take a personal loan for?",
          "Is there a closing charge on a floating rate loan taken by an individual?"]:
    check("guard silent: " + q, scope_guard(q) is None)

for f in ("data/eval/questions.jsonl", "data/eval/heldout.jsonl"):
    if not os.path.exists(f):
        continue
    rows = [json.loads(l) for l in open(f)]
    fp = [r["question"] for r in rows if r["gold_phrases"] and scope_guard(r["question"])]
    caught = [r["question"] for r in rows if not r["gold_phrases"] and scope_guard(r["question"])]
    check(f"{f}: guard fires on 0 answerable questions", not fp)
    for q in fp:
        print("     FALSE POSITIVE:", q)
    print(f"     info: guard also catches {len(caught)} unanswerable question(s) before the LLM")

# ---- numeric grounding + citation recovery ----
CHUNKS = [
    (1, "home_loan_eligibility.md", "Home Loan Eligibility Policy. The minimum CIBIL score for approval is 750. The loan amount must not exceed 80 percent of the property value."),
    (2, "loan_limits.md", "The minimum personal loan amount is INR 50,000 and the maximum is INR 15 lakh. The maximum personal loan tenure is 5 years."),
    (3, "loan_limits.md", "The minimum home loan amount is INR 10 lakh and the maximum is INR 5 crore. The maximum home loan tenure is 30 years."),
    (4, "prepayment.md", "Foreclosure is allowed after 12 EMIs. A foreclosure charge of 4 percent applies on the outstanding principal for loans under 36 months old."),
    (5, "collections_v2.md", "From day 90 the account becomes a Non-Performing Asset (NPA)."),
]
def run(q, ans, cites):
    return validate({"abstain": False, "answer": ans, "citations": cites}, q, CHUNKS, META)

o = run("What is the maximum home loan amount?", "The maximum home loan amount is INR 5 crore.", [1])
check("wrong citation recovered to chunk 3 (5 crore)", not o["abstain"] and o["citations"] == [3])

o = run("What is the maximum personal loan tenure?", "The maximum personal loan tenure is 5 years.", [3])
check("wrong citation recovered to chunk 2 (5 years)", not o["abstain"] and o["citations"] == [2])

o = run("What share of the property value can the bank finance for a personal loan?", "80 percent.", [1])
check("home rule not applied to personal loan -> abstain", o["abstain"])

o = run("What is the minimum credit score for a home loan?", "750", [1])
check("bare number 750 accepted", not o["abstain"])

o = run("A borrower has paid 14 EMIs on a 24-month fixed rate loan and wants to close it. What will it cost?",
        "Foreclosure is allowed after 12 EMIs and 14 EMIs have been paid, so a 4 percent charge applies.", [4])
check("numbers repeated from the question are not required in the source", not o["abstain"])

o = run("After how many days does a loan become an NPA?", "After 90 days.", [5])
check("'day 90' in source supports '90 days' in answer", not o["abstain"])

o = run("What is the maximum amount for a home loan?", "The maximum is INR 7 crore.", [3])
check("invented amount -> abstain", o["abstain"])

print("\nFAILED" if fails else "\nALL PASSED", fails if fails else "")
sys.exit(1 if fails else 0)
