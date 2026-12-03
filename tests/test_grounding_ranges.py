import sys
sys.path.insert(0, "src")
from grounding import claims_supported

T = "Applicants must be between 23 and 65 years of age at the time of application."
Q = "What is the youngest age at which someone can get a home loan?"
ok = [claims_supported("The youngest age is 23 years.", [T], Q),
      claims_supported("23-65 years", [T], Q),
      not claims_supported("The youngest age is 24 years.", [T], Q)]
print("PASS" if all(ok) else "FAIL", ok)
sys.exit(0 if all(ok) else 1)
