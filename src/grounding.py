import re

SUPPORTED = {"personal", "home", "housing", "house"}
GENERIC = {
    "a", "an", "the", "my", "your", "our", "their", "his", "her", "its", "this", "that",
    "these", "those", "any", "each", "every", "one", "same", "such", "whole", "entire",
    "full", "new", "old", "existing", "current", "previous", "older", "earlier", "fixed",
    "floating", "variable", "rate", "term", "short", "long", "small", "large", "total",
    "first", "other", "another", "particular", "specific", "individual", "single", "joint",
    "regular", "normal", "standard", "bank", "get", "take", "close", "repay", "prepay",
    "foreclose", "closing", "closed", "paid", "taken", "of", "for", "on", "to", "per",
    "and", "or", "with", "without", "if", "when", "what", "which", "does", "do", "can",
    "will", "would", "should", "is", "are", "was", "were", "have", "has", "had", "i", "we",
    "you", "they", "he", "she", "it", "me", "us", "them", "not", "no",
}
UNITS = r"percent|year|workingday|day|emi|month|lakh|crore|time"
NUM = r"\d+(?:\.\d+)?"


def scope_guard(question):
    """Return a reason string if the question names a loan product we don't cover."""
    q = question.lower().replace("’", "'")
    if re.search(r"\bloans?\s+(against|secured)\b", q):
        return "unsupported_product: secured loan"
    for m in re.finditer(r"\b([a-z][a-z'\-]*)\s+loans?\b", q):
        w = m.group(1)
        if w in SUPPORTED or w in GENERIC or w.endswith("'s"):
            continue
        return f"unsupported_product: {w}"
    return None


def _norm(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = s.replace("%", " percent")
    s = re.sub(r"\bworking days?\b", "workingday", s)
    s = re.sub(r"\b(years?|yrs?)\b", "year", s)
    s = re.sub(r"\bdays?\b", "day", s)
    s = re.sub(r"\bemis?\b", "emi", s)
    s = re.sub(r"\bmonths?\b", "month", s)
    s = re.sub(r"\btimes\b", "time", s)
    return re.sub(r"\s+", " ", s)


def numbers(s):
    return set(re.findall(rf"(?<![\w.]){NUM}(?!\w)", _norm(s)))


def unit_claims(s):
    t = _norm(s)
    out = set(re.findall(rf"({NUM})\s*({UNITS})\b", t))
    out |= {(n, "day") for n in re.findall(r"\bday\s+(\d+)\b", t)}
    for a, b, u in re.findall(rf"({NUM})\s*(?:and|to|-)\s*({NUM})\s*({UNITS})\b", t):
        out |= {(a, u), (b, u)}
    return out


def claims_supported(answer, texts, question=""):
    """Every number/unit claim in the answer must appear in the cited text,
    unless the question itself already contained it."""
    t = " ".join(texts)
    need_nums = numbers(answer) - numbers(question)
    need_units = unit_claims(answer) - unit_claims(question)
    return need_nums <= numbers(t) and need_units <= unit_claims(t)


def question_loan_type(q):
    p = re.search(r"\bpersonal\b", q, re.I)
    h = re.search(r"\b(home|house|housing)\b", q, re.I)
    if p and not h:
        return "personal"
    if h and not p:
        return "home"
    return None


def _abstain(out, reason):
    out.update(abstain=True, answer="", citations=[], reason=reason)
    return out


def validate(out, question, chunks, meta):
    """chunks: list of (id, source, content) in rank order. Citations are 1-based indexes."""
    if out.get("abstain"):
        return out
    ans = str(out.get("answer", "")).strip()
    if not ans:
        return _abstain(out, "empty_answer")
    qtype = question_loan_type(question)

    def type_ok(c):
        return qtype is None or meta.get(c[1], ("general", "current"))[0] in (qtype, "general")

    idxs = [i for i in out.get("citations", []) if isinstance(i, int) and 1 <= i <= len(chunks)]
    cited = [chunks[i - 1] for i in idxs]
    if cited and all(type_ok(c) for c in cited) and claims_supported(ans, [c[2] for c in cited], question):
        return out
    for i, c in enumerate(chunks, 1):          # citation recovery, in rank order
        if type_ok(c) and claims_supported(ans, [c[2]], question):
            out["citations"] = [i]
            out["recovered"] = True
            return out
    # Multi-fact answers: allow the claims to be spread across several retrieved chunks.
    pool = [(i, c) for i, c in enumerate(chunks, 1) if type_ok(c)]
    if pool and claims_supported(ans, [c[2] for _, c in pool], question):
        need_n = numbers(ans) - numbers(question)
        need_u = unit_claims(ans) - unit_claims(question)
        picked = []
        for i, c in pool:
            n, u = numbers(c[2]), unit_claims(c[2])
            if (need_n & n) or (need_u & u):
                picked.append(i)
                need_n = need_n - n
                need_u = need_u - u
            if not need_n and not need_u:
                break
        if picked:
            out["citations"] = picked
            out["recovered"] = True
            return out
    return _abstain(out, "ungrounded")
