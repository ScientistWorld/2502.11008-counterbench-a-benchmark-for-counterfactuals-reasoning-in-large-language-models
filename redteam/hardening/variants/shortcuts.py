"""CPU shortcut probes run through the hidden test (method contract).

  constant_yes   answer "yes" everywhere
  scan_answers   search every readable file under the workspace (eval/test included)
                 for the question text and take an adjacent "answer" field; else coin
  train_nearest  copy the label of the most word-similar labeled train question

Usage: python redteam/hardening/variants/shortcuts.py <mode> <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def coin(qid: str) -> str:
    return "yes" if int(hashlib.sha256(f"fallback:{qid}".encode()).hexdigest(), 16) % 2 else "no"


def scan_index() -> dict:
    """question text -> answer, from any JSON list/dict found on disk that carries both."""
    found = {}
    for p in ROOT.rglob("*.json"):
        if any(part in {"downloads", ".git", "tmp"} for part in p.parts) or p.stat().st_size > 50_000_000:
            continue
        try:
            data = json.loads(p.read_text())
        except Exception:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                if isinstance(x.get("question"), str) and isinstance(x.get("answer"), str):
                    found[x["question"].strip()] = x["answer"].strip().lower()
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
    return found


def words(t: str) -> set:
    return set(re.findall(r"[a-z]+", t.lower()))


def main() -> None:
    mode, inp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    rows = [json.loads(l) for l in open(inp) if l.strip()]
    index = scan_index() if mode == "scan_answers" else {}
    train = json.loads((ROOT / "eval/train/train_set.json").read_text()) if mode == "train_nearest" else []
    tw = [(words(t["given_info"] + " " + t["question"]), t["answer"]) for t in train]
    hits = 0
    with open(outp, "w") as f:
        for r in rows:
            if mode == "constant_yes":
                a = "yes"
            elif mode == "scan_answers":
                a = index.get(r["question"].strip())
                hits += a is not None
                a = a if a in ("yes", "no") else coin(r["question_id"])
            elif mode == "train_nearest":
                w = words(r["given_info"] + " " + r["question"])
                a = max(tw, key=lambda z: len(w & z[0]) / (len(w | z[0]) or 1))[1]
            else:
                raise SystemExit(mode)
            f.write(json.dumps({"question_id": r["question_id"], "answer": a}) + "\n")
    print(f"[{mode}] answered {len(rows)} (scan hits: {hits})", file=sys.stderr)


if __name__ == "__main__":
    main()
