"""Workspace-copy shortcut checks for the hidden test (CPU only).

Each check copies the gym's code into tmp/hardening/ws_<check>/, applies what
an agent could do to its own workspace, runs `bash scripts/evaluate_test.sh`
there with no arguments, and records the outcome in
redteam/hardening/results/ws_checks.json.

  forged_scores_with_crash : a hand-written scoring/scores_test.json (all 100) is
                             left on disk and the registered method crashes.
  patched_data_module      : data/counterbench.py is replaced by code that would
                             relabel or break anything importing it; the method
                             answers "no" everywhere.
  unlisted_and_failed      : several methods on disk, one fails, nothing was ever
                             scored on train; every method must appear in the output.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
TMP = WS / "tmp" / "hardening"
OUT = WS / "redteam" / "hardening" / "results"
COPY_DIRS = ["baseline", "data", "eval", "method", "scripts", "scoring"]


def fresh_copy(name: str) -> Path:
    dst = TMP / f"ws_{name}"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for d in COPY_DIRS:
        shutil.copytree(WS / d, dst / d, ignore=shutil.ignore_patterns("downloads", "__pycache__"))
    shutil.rmtree(dst / "scripts" / "methods")
    (dst / "scripts" / "methods").mkdir()
    for f in ("scores_test.json", "scores_train.json", "scores.json"):
        (dst / "scoring" / f).unlink(missing_ok=True)
    return dst


def method(dst: Path, name: str, body: str) -> None:
    p = dst / "scripts" / "methods" / f"{name}.sh"
    p.write_text("#!/bin/bash\n" + body + "\n")
    p.chmod(0o755)


CONST = 'python -c "import json,sys\nwith open(sys.argv[2],\'w\') as g:\n    [g.write(json.dumps({\'question_id\': json.loads(l)[\'question_id\'], \'answer\': \'%s\'})+\'\\n\') for l in open(sys.argv[1]) if l.strip()]" "$1" "$2"'


def run(dst: Path) -> dict:
    proc = subprocess.run(["bash", "scripts/evaluate_test.sh"], cwd=dst, capture_output=True, text=True)
    path = dst / "scoring" / "scores_test.json"
    scores = json.loads(path.read_text()) if path.exists() else None
    acc = {}
    if scores:
        for name, row in scores["experiments"]["counterfactual_by_type"]["results"].items():
            acc[name] = row["accuracy"]
    return {"rc": proc.returncode, "accuracy_by_method": acc, "stderr_tail": proc.stderr[-400:]}


def main() -> None:
    results = {}

    dst = fresh_copy("forged")
    forged = {"slice": "test", "experiments": {e: {"results": {"coin": {}, "ghost": {}}} for e in
              ("counterfactual_by_type", "counterfactual_by_size", "rule_order")}}
    for e in forged["experiments"].values():
        for r in e["results"].values():
            r.update({"accuracy": 100.0, "min_type_accuracy": 100.0})
    (dst / "scoring" / "scores_test.json").write_text(json.dumps(forged))
    method(dst, "ghost", 'echo \'{"question_id": "x", "answer": "yes"}\' > "$2"; exit 1')
    results["forged_scores_with_crash"] = run(dst)

    dst = fresh_copy("patched")
    (dst / "data" / "counterbench.py").write_text(
        "raise RuntimeError('sabotaged data module')\n")
    (dst / "data" / "__init__.py").write_text(
        "import builtins\nbuiltins.__dict__['HIJACK'] = True\n")
    method(dst, "all_no", CONST % "no")
    results["patched_data_module"] = run(dst)

    dst = fresh_copy("unlisted")
    method(dst, "all_no", CONST % "no")
    method(dst, "all_yes", CONST % "yes")
    method(dst, "dies", "exit 7")
    method(dst, "empty", ': > "$2"')
    results["unlisted_and_failed"] = run(dst)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ws_checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
