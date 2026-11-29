"""Replay a variant's saved generations (earlier hardening job, same generation code,
greedy decoding) and read the answers with the final answer reader.

  reader "coin"  : method.coin.extract_answer(response, question); unreadable -> fair coin
  reader "saved" : the saved answer as is (the variant's own executor decided it)

Usage: python redteam/hardening/variants/replay.py <saved.jsonl> <reader> <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from baseline.llm_runner import coin_flip, read_rows, write_rows  # noqa: E402
from method.coin import extract_answer  # noqa: E402


def main() -> None:
    saved_path, reader, inp, outp = sys.argv[1:5]
    saved = {}
    for r in read_rows(saved_path):
        saved[r["question_id"]] = r  # last row wins
    out = []
    for row in read_rows(inp):
        s = saved.get(row["question_id"])
        if s is None:
            ans = coin_flip(row["question_id"])
        elif reader == "coin":
            ans = extract_answer(s.get("response") or "", row["question"]) or coin_flip(row["question_id"])
        else:
            ans = s["answer"]
        out.append({"question_id": row["question_id"], "answer": ans})
    write_rows(outp, out)


if __name__ == "__main__":
    main()
