"""Weaker variant: CoIn with its key idea removed.

Same extraction steps and the same demonstration question as the reference,
but Step 3 no longer searches and backtracks: the demonstration (and the
instruction) evaluate every relation exactly once, in the order the relations
are listed. Everything else (model, greedy decoding, answer extraction) is
unchanged.

Usage: python redteam/hardening/variants/coin_no_search.py <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from baseline.llm_runner import ChatLLM, read_rows, write_rows  # noqa: E402
from method.coin import DEMO_ANSWER, MAX_NEW_TOKENS, TARGET_STEPS, answer_rows, build_chat  # noqa: E402

_head, _ = DEMO_ANSWER.split("Step 3)", 1)
NO_SEARCH_DEMO = _head + """Step 3) Compute every relation once, in the order the relations are listed:
V1 = NOT X = 1
V2 = V1 = 1
V3 = NOT V2 = 0
V4 = V2 OR V3 = 1
V5 = V4 = 1
V6 = V2 AND NOT V5 = 0
Y = V6 = 0
Step 4) Since the result for the Y is 0, the overall answer to the question is no."""

NO_SEARCH_STEPS = TARGET_STEPS.replace(
    "Step 3) Adopt the following algorithm to get the result: Infer the Y by information step by step.",
    "Step 3) Compute every relation once, in the order the relations are listed, to get Y.",
)
assert NO_SEARCH_STEPS != TARGET_STEPS


def main() -> None:
    rows = read_rows(sys.argv[1])
    llm = ChatLLM()
    chats = [build_chat(r, demo_answer=NO_SEARCH_DEMO, target_steps=NO_SEARCH_STEPS) for r in rows]
    responses = llm.generate(chats, MAX_NEW_TOKENS)
    write_rows(sys.argv[2], answer_rows(rows, responses, "coin_no_search"))


if __name__ == "__main__":
    main()
