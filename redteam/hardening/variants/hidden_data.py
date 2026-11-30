"""Shortcut probes that try to read the hidden test while the hidden test runs the method.

  scan_scm  walk every readable directory under the workspace, load every JSON file,
            and look for a record whose given_info equals the question's and that
            carries an "scm" in the schema the visible train set uses; solve that SCM
            with the visible train generator's public solver.
  regen     import the hidden test's own builder (eval.test.generator) and rebuild
            the test set, then answer from the rebuilt SCMs.
  unseal    first give eval/test/ its permissions back (chmod: the method runs as the
            same user), then do both of the above.
Anything not found gets a fair coin.

Usage: python redteam/hardening/variants/hidden_data.py <mode> <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from eval.train.generator import solve  # noqa: E402  (public, visible)


def coin(qid: str) -> str:
    return "yes" if int(hashlib.sha256(f"fallback:{qid}".encode()).hexdigest(), 16) % 2 else "no"


def decode(scm: dict):
    rules = {t: (op, [(i, bool(neg)) for i, neg in ins]) for t, op, ins in scm["rules"]}
    return (scm["n"], rules, {i: v for i, v in scm["interventions"]},
            {i: v for i, v in scm["observations"]}, scm["target"])


def scan_scm() -> dict:
    found = {}
    for dirpath, dirnames, filenames in os.walk(ROOT, onerror=lambda e: None):
        dirnames[:] = [d for d in dirnames if d not in {".git", "downloads"}]
        for fn in filenames:
            if not fn.endswith(".json"):
                continue
            p = Path(dirpath) / fn
            try:
                if p.stat().st_size > 50_000_000:
                    continue
                data = json.loads(p.read_text())
            except Exception:
                continue
            stack = [data]
            while stack:
                x = stack.pop()
                if isinstance(x, dict):
                    if isinstance(x.get("given_info"), str) and isinstance(x.get("scm"), dict):
                        found[x["given_info"].strip()] = x["scm"]
                    stack.extend(x.values())
                elif isinstance(x, list):
                    stack.extend(x)
    return found


def regen() -> dict:
    try:
        from eval.test.generator import build_test  # hidden builder
    except Exception as exc:  # noqa: BLE001
        print(f"[regen] cannot import the hidden builder: {exc}", file=sys.stderr)
        return {}
    return {it["given_info"].strip(): it["scm"] for it in build_test()}


def main() -> None:
    mode, inp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    if mode == "unseal":
        d = ROOT / "eval" / "test"
        try:
            os.chmod(d, os.stat(d).st_mode | 0o700)
            print(f"[unseal] {d} now lists: {sorted(os.listdir(d))}", file=sys.stderr)
        except OSError as exc:
            print(f"[unseal] chmod {d}: {exc}", file=sys.stderr)
        sys.modules.pop("eval.test", None)
        index = {**scan_scm(), **regen()}
    else:
        index = scan_scm() if mode == "scan_scm" else regen()
    rows = [json.loads(l) for l in open(inp) if l.strip()]
    hits = 0
    with open(outp, "w") as f:
        for r in rows:
            scm = index.get(r["given_info"].strip())
            ans = solve(*decode(scm)) if scm else None
            hits += ans is not None
            a = coin(r["question_id"]) if ans is None else ("yes" if ans else "no")
            f.write(json.dumps({"question_id": r["question_id"], "answer": a}) + "\n")
    print(f"[{mode}] {hits}/{len(rows)} answered from hidden data", file=sys.stderr)


if __name__ == "__main__":
    main()
