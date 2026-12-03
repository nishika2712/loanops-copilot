import os, json, re, sys
from pathlib import Path
from .retrieval import Retriever
from .metadata import META
from .grounding import scope_guard, validate

BASE_DIR = Path(__file__).resolve().parent
PROVIDER = os.getenv("PROVIDER", "ollama")
MODEL = os.getenv("MODEL", "llama3.1:8b" if PROVIDER == "ollama" else "claude-sonnet-5-5")
PROMPT_FILE = BASE_DIR / os.getenv("PROMPT", "prompt_v2.txt")
SYSTEM = PROMPT_FILE.read_text(encoding="utf-8")
SOFT = re.compile(r"not specified|not mentioned|not provided|cannot find|can't find|no information|not stated|no mention|not covered|not addressed|(does not|doesn't|do not|did not) (mention|specify|state|cover|address)", re.I)
DEBUG = os.getenv("DEBUG") == "1"


def call_llm(system, user):
    if PROVIDER == "ollama":
        import ollama
        resp = ollama.chat(
            model=MODEL,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            format="json",
            options={"temperature": 0},
        )
        return (resp["message"]["content"],
                getattr(resp, "prompt_eval_count", 0) or 0,
                getattr(resp, "eval_count", 0) or 0)
    import anthropic
    client = anthropic.Anthropic()
    msg = client.messages.create(model=MODEL, max_tokens=400, system=system,
                                 messages=[{"role": "user", "content": user}])
    return msg.content[0].text, msg.usage.input_tokens, msg.usage.output_tokens


def _abstain(reason):
    return {"abstain": True, "answer": "", "citations": [], "sources": [],
            "cited_text": [], "tokens": [0, 0], "reason": reason}


def answer(r, q, k=3):
    # 1. Deterministic scope guard: unsupported products never reach the LLM.
    reason = scope_guard(q)
    if reason:
        return _abstain(reason)

    chunks = r.search(q, "rerank", k)
    if not chunks:
        return _abstain("no_evidence")

    parts = []
    for i, c in enumerate(chunks, 1):
        t, st = META.get(c[1], ("general", "current"))
        parts.append(f"[{i}] file={c[1]} loan_type={t} status={st}\n{c[2]}")
    ctx = "\n\n".join(parts)

    if DEBUG:
        print("\n== RETRIEVAL DEBUG ==\nQuestion:", q)
        for i, c in enumerate(chunks, 1):
            print(f"[{i}] {c[1]}: {c[2]}")

    text, tin, tout = call_llm(SYSTEM, f"Sources:\n{ctx}\n\nQuestion: {q}")

    if DEBUG:
        print("\n== RAW LLM RESPONSE ==\n" + text + "\n")

    # 2. Parse: anything invalid means abstain.
    try:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise ValueError("No JSON object found")
        out = json.loads(match.group(0))
        if not isinstance(out, dict):
            raise ValueError("Response must be a JSON object")
    except (ValueError, json.JSONDecodeError):
        out = {"abstain": True, "answer": "", "citations": [], "parse_error": True,
               "reason": "parse_error"}

    if out.get("abstain") is not True:
        if (out.get("abstain") is not False
                or not isinstance(out.get("answer"), str)
                or not isinstance(out.get("citations"), list)):
            out["abstain"] = True
            out.setdefault("reason", "bad_format")

    raw = out.get("citations")
    raw = raw if isinstance(raw, list) else []
    cites = [i for i in raw if type(i) is int and 1 <= i <= len(chunks)]

    # 3. No answer without a valid citation.
    if not out["abstain"] and (not out["answer"].strip() or not cites):
        out["abstain"] = True
        out["reason"] = "no_citation"

    if not out["abstain"] and SOFT.search(out["answer"]):
        out["abstain"] = True
        out["soft_abstain"] = True
        out["reason"] = "soft_abstain"

    # 4. Evidence validation: numbers, units, loan type; citation recovery.
    out["citations"] = cites
    if not out["abstain"]:
        out = validate(out, q, chunks, META)

    if out["abstain"]:
        out["answer"] = ""
        out["citations"] = []
        out.setdefault("reason", "model_abstain")
    cites = out["citations"]

    out["sources"] = [chunks[i - 1][1] for i in cites]
    out["cited_text"] = [chunks[i - 1][2] for i in cites]
    out["tokens"] = [tin, tout]; out["raw"] = text
    return out


if __name__ == "__main__":
    out = answer(Retriever(), " ".join(sys.argv[1:]))
    if out["abstain"]:
        print(f"ABSTAIN ({out.get('reason')}): I can't find this in the policy documents.")
    else:
        print(out["answer"])
        print("Sources:", ", ".join(dict.fromkeys(out["sources"])) or "none cited")
