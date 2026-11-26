"""Standard prompting baseline (the paper's "Standard" strategy) on the same local LLM.

The question is asked directly with the paper's answer-format instruction
("Start your answer with "Yes" or "No", followed by additional reasoning or
evidence to support your explanation."), greedy decoding.

Usage: python -m baseline.standard_llm <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import re
import sys

from baseline.llm_runner import ChatLLM, coin_flip, log_responses, read_rows, write_rows

MAX_NEW_TOKENS = 128
INSTRUCTION = ('Start your answer with "Yes" or "No", followed by additional reasoning or evidence to '
               'support your explanation.')


def build_chat(row: dict) -> list[dict]:
    return [{"role": "user", "content": f"{row['given_info'].strip()} {row['question'].strip()}\n\n{INSTRUCTION}"}]


def extract_answer(response: str) -> str | None:
    text = response.strip().lower().replace("*", "")
    m = re.match(r"^\W*(yes|no)\b", text)
    if m:
        return m.group(1)
    m = re.search(r"\b(yes|no)\b", text)
    return m.group(1) if m else None


def main() -> None:
    inp, outp = sys.argv[1], sys.argv[2]
    rows = read_rows(inp)
    llm = ChatLLM()
    responses = llm.generate([build_chat(r) for r in rows], MAX_NEW_TOKENS)
    out = []
    for row, resp in zip(rows, responses):
        ans = extract_answer(resp)
        out.append({"question_id": row["question_id"], "answer": ans or coin_flip(row["question_id"]),
                    "extracted": ans is not None, "response": resp})
    log_responses("standard", out)
    write_rows(outp, out)


if __name__ == "__main__":
    main()
