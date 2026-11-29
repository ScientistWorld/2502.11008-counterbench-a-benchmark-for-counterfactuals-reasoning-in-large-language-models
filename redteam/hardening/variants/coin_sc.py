"""Better variant (same paradigm, more test-time compute): CoIn + self-consistency.

The reference CoIn prompt, sampled K=5 times per question (temperature 0.7,
top-p 0.95, fixed seed); the answer is the majority over the samples whose
answer could be extracted.

Usage: python redteam/hardening/variants/coin_sc.py <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from baseline.llm_runner import ChatLLM, coin_flip, log_responses, read_rows, write_rows  # noqa: E402
from method.coin import MAX_NEW_TOKENS, build_chat, extract_answer  # noqa: E402

K = 5


def main() -> None:
    rows = read_rows(sys.argv[1])
    llm = ChatLLM()
    chats = [build_chat(r) for r in rows for _ in range(K)]
    responses = llm.generate(chats, MAX_NEW_TOKENS, sample=True, temperature=0.7, top_p=0.95, seed=0)
    out = []
    for i, row in enumerate(rows):
        votes = [extract_answer(t, row["question"]) for t in responses[i * K:(i + 1) * K]]
        tally = Counter(v for v in votes if v)
        if tally and (len(tally) == 1 or tally.most_common(2)[0][1] > tally.most_common(2)[1][1]):
            ans = tally.most_common(1)[0][0]
        else:
            ans = coin_flip(row["question_id"])
        out.append({"question_id": row["question_id"], "answer": ans, "votes": votes})
    log_responses("coin_sc", out)
    write_rows(sys.argv[2], out)


if __name__ == "__main__":
    main()
