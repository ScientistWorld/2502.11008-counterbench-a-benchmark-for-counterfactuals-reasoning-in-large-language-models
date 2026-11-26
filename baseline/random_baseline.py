"""Random-guess baseline: a deterministic fair coin per question (seeded by question_id).

Usage: python -m baseline.random_baseline <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import hashlib
import json
import sys

SEED = "counterfactual-random-v2"


def main() -> None:
    inp, outp = sys.argv[1], sys.argv[2]
    with open(inp) as f, open(outp, "w") as g:
        for line in f:
            if not line.strip():
                continue
            qid = json.loads(line)["question_id"]
            bit = int(hashlib.sha256(f"{SEED}:{qid}".encode()).hexdigest(), 16) % 2
            g.write(json.dumps({"question_id": qid, "answer": "yes" if bit else "no"}) + "\n")


if __name__ == "__main__":
    main()
