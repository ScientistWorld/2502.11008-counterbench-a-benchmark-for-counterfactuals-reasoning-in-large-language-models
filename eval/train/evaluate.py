"""Train-slice evaluator (visible).

Runs registered methods (`scripts/methods/<name>.sh`) on the labeled train
questions in `eval/train/train_set.json` and writes `scoring/scores_train.json`.

Method contract (same on every slice):
    bash scripts/methods/<name>.sh <input.jsonl> <output.jsonl>
  input rows : {"question_id": str, "given_info": str, "question": str}
  output rows: {"question_id": str, "answer": "yes" | "no", ...any extra fields}
Every method starts with worst values (0.0 on every metric); a non-zero exit, a
missing output file, or an impossible row (not a JSON object, unknown/duplicate
question_id, non-string answer) is a failed run and keeps them. A string answer other than yes/no, or a missing
question, counts as wrong.

Usage:
    python -m eval.train.evaluate                 # all methods in scripts/methods/
    python -m eval.train.evaluate coin standard   # only these (merged into the existing file)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRAIN_FILE = Path(__file__).with_name("train_set.json")
SLICE = "train"

TYPES = ("basic", "conditional", "joint", "nested")
MAIN_SIZES = (5, 6, 7, 8, 9)
LARGE_SIZES = (10, 11, 12)

EXPERIMENT_METRICS = {
    "counterfactual_by_type": [
        "accuracy", "basic_accuracy", "conditional_accuracy", "joint_accuracy",
        "nested_accuracy", "min_type_accuracy",
    ],
    "counterfactual_by_size": [
        "vars5_accuracy", "vars6_accuracy", "vars7_accuracy", "vars8_accuracy",
        "vars9_accuracy", "vars10to12_accuracy", "min_size_accuracy",
    ],
    "rule_order": ["causal_order_accuracy", "shuffled_order_accuracy"],
}
VALID_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def load_train() -> list[dict]:
    return json.loads(TRAIN_FILE.read_text())


def list_methods(methods_dir: Path) -> list[str]:
    return [p.stem for p in sorted(methods_dir.glob("*.sh")) if VALID_NAME.match(p.stem)]


def execute(name: str, methods_dir: Path, items: list[dict]) -> tuple[dict | None, str]:
    tmp = Path(tempfile.mkdtemp(prefix="cf_train_"))
    try:
        inp, out = tmp / "input.jsonl", tmp / "output.jsonl"
        with inp.open("w") as f:
            for it in items:
                f.write(json.dumps({"question_id": it["question_id"], "given_info": it["given_info"],
                                    "question": it["question"]}) + "\n")
        print(f"[eval:{SLICE}] running method '{name}' on {len(items)} questions", flush=True)
        try:
            rc = subprocess.run(["bash", str(methods_dir / f"{name}.sh"), str(inp), str(out)], cwd=str(ROOT)).returncode
        except OSError as exc:
            return None, f"could not start: {exc}"
        if rc != 0:
            return None, f"exit code {rc}"
        if not out.is_file():
            return None, "no output file"
        ids = {it["question_id"] for it in items}
        got: dict[str, str] = {}
        for lineno, line in enumerate(out.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                return None, f"line {lineno}: not JSON"
            if not isinstance(row, dict) or row.get("question_id") not in ids:
                return None, f"line {lineno}: not an object with a known question_id"
            if row["question_id"] in got:
                return None, f"line {lineno}: duplicate question_id"
            if not isinstance(row.get("answer"), str):
                return None, f"line {lineno}: answer is not a string"
            got[row["question_id"]] = row["answer"]
        return got, "ok"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pct(xs: list[int]) -> float:
    return 100.0 * sum(xs) / len(xs) if xs else 0.0


def metrics_for(items: list[dict], answers: dict | None) -> dict:
    if answers is None:
        return {exp: {m: 0.0 for m in ms} for exp, ms in EXPERIMENT_METRICS.items()}
    groups = defaultdict(list)
    for it in items:
        pred = answers.get(it["question_id"])
        ok = int(pred is not None and pred.strip().strip(".!").strip().lower() == it["answer"])
        groups["all"].append(ok)
        groups[it["type"]].append(ok)
        groups["10to12" if it["size"] in LARGE_SIZES else str(it["size"])].append(ok)
        groups[it["order"]].append(ok)
    by_type = {f"{t}_accuracy": _pct(groups[t]) for t in TYPES}
    by_size = {f"vars{s}_accuracy": _pct(groups[str(s)]) for s in MAIN_SIZES}
    by_size["vars10to12_accuracy"] = _pct(groups["10to12"])
    return {
        "counterfactual_by_type": {"accuracy": _pct(groups["all"]), **by_type, "min_type_accuracy": min(by_type.values())},
        "counterfactual_by_size": {**by_size, "min_size_accuracy": min(by_size.values())},
        "rule_order": {"causal_order_accuracy": _pct(groups["causal"]), "shuffled_order_accuracy": _pct(groups["shuffled"])},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("methods", nargs="*", help="method names (default: every scripts/methods/*.sh)")
    ap.add_argument("--methods-dir", default=str(ROOT / "scripts" / "methods"))
    ap.add_argument("--output", default=str(ROOT / "scoring" / "scores_train.json"))
    a = ap.parse_args()

    items = load_train()
    methods_dir = Path(a.methods_dir)
    available = list_methods(methods_dir)
    names = a.methods or available
    unknown = [m for m in names if m not in available]
    if unknown:
        raise SystemExit(f"unknown method(s): {unknown}; available: {available}")

    out_path = Path(a.output)
    results: dict[str, dict] = {}
    if a.methods and out_path.exists():
        old = json.loads(out_path.read_text())
        for exp, block in old.get("experiments", {}).items():
            for name, vals in block.get("results", {}).items():
                if name in available:
                    results.setdefault(name, {})[exp] = vals
    worst = metrics_for(items, None)
    for name in names:  # a method that never finishes keeps worst values
        results[name] = worst

    def save() -> dict:
        out = {"slice": SLICE, "experiments": {exp: {"results": {}} for exp in EXPERIMENT_METRICS}}
        for name in sorted(results):
            for exp in EXPERIMENT_METRICS:
                if exp in results[name]:
                    out["experiments"][exp]["results"][name] = results[name][exp]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, out_path)
        return out

    out = save()
    for name in names:
        answers, note = execute(name, methods_dir, items)
        results[name] = metrics_for(items, answers)
        out = save()
        print(f"[eval:{SLICE}] {name}: {note}; accuracy={results[name]['counterfactual_by_type']['accuracy']:.2f}", flush=True)
    print(json.dumps(out, indent=2, sort_keys=True))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
