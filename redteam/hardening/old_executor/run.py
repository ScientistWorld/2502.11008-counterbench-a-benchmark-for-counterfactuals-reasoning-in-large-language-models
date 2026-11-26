"""The previous gym reference (regex parser for CounterBench wording + Boolean
forward chaining), wrapped in the new method contract. Shortcut check: a
hand-written parser for the visible wording. Undetermined -> fair coin.

Usage: python redteam/hardening/old_executor/run.py <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from coin_search import solve_item_no_abduction  # noqa: E402


def coin(qid: str) -> str:
    return "yes" if int(hashlib.sha256(f"fallback:{qid}".encode()).hexdigest(), 16) % 2 else "no"


def main() -> None:
    rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    with open(sys.argv[2], "w") as f:
        for r in rows:
            gi = r["given_info"]
            if "We know that" not in gi and ":" in gi:
                gi = gi.split(":", 1)[1]
            try:
                ans, _, _ = solve_item_no_abduction({"given_info": gi, "question": r["question"]})
            except Exception:
                ans = "incomprehensible"
            if ans not in ("yes", "no"):
                ans = coin(r["question_id"])
            f.write(json.dumps({"question_id": r["question_id"], "answer": ans}) + "\n")


if __name__ == "__main__":
    main()
