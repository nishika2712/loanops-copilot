import os, json, re, sys
from retrieval import Retriever
from metadata import META

PROVIDER = os.getenv("PROVIDER", "ollama")
MODEL = os.getenv("MODEL", "llama3.2" if PROVIDER == "ollama" else "claude-sonnet-5-5")
PROMPT_FILE = os.getenv("PROMPT_FILE", "src/prompt_v2.txt")
SYSTEM = open(PROMPT_FILE).read()
SOFT = re.compile(r"not specified|not mentioned|not provided|cannot find|can't find|no information|not stated", re.I)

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

def answer(r, q, k=3):
    os.environ["FILTER"] = "1"
    chunks = r.search(q, "rerank", k)
    parts = []
    for i, c in enumerate(chunks, 1):
        t, st = META.get(c[1], ("general", "current"))
        parts.append(f"[{i}] file={c[1]} loan_type={t} status={st}\n{c[2]}")
    ctx = "\n\n".join(parts)
    text, tin, tout = call_llm(SYSTEM, f"Sources:\n{ctx}\n\nQuestion: {q}")
    try:
        out = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception:
        out = {"abstain": False, "answer": text, "citations": [], "parse_error": True}
    out.setdefault("abstain", False)
    out.setdefault("answer", "")
    if not out["abstain"] and SOFT.search(str(out["answer"])):
        out.update(abstain=True, soft_abstain=True, answer="", citations=[])
    cites = [i for i in out.get("citations", []) if isinstance(i, int) and 1 <= i <= len(chunks)]
    out["sources"] = [chunks[i - 1][1] for i in cites]
    out["cited_text"] = [chunks[i - 1][2] for i in cites]
    out["tokens"] = [tin, tout]
    return out

if __name__ == "__main__":
    out = answer(Retriever(), " ".join(sys.argv[1:]))
    if out["abstain"]:
        print("ABSTAIN: I can't find this in the policy documents.")
    else:
        print(out["answer"])
        print("Sources:", ", ".join(dict.fromkeys(out["sources"])) or "none cited")
