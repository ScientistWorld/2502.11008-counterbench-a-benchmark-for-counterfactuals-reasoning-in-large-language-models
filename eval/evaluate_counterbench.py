"""Paper-data check: run registered methods on the released CounterBench alpha set.

This is the paper's own benchmark (1,000 questions, CounterBench wording, rules
always listed in causal order). It reproduces the paper's comparison on the
paper's data and writes `scoring/scores.json`. It is not the ranked test: the
ranked slices are `scripts/evaluate_train.sh` / `scripts/evaluate_test.sh`.

Same method contract as the train/test evaluators:
    bash scripts/methods/<name>.sh <input.jsonl> <output.jsonl>

Usage:
    python -m eval.evaluate_counterbench                 # all methods
    python -m eval.evaluate_counterbench coin standard   # a subset (merged into scores.json)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from data.counterbench import graph_size, load_alpha, method_inputs

ROOT = Path(__file__).resolve().parents[1]
TYPES = ("basic", "conditional", "joint", "nested")
SIZES = (5, 6, 7, 8, 9)


def run(name: str, methods_dir: Path, rows: list[dict]) -> tuple[dict | None, str]:
    tmp = Path(tempfile.mkdtemp(prefix="cf_cb_"))
    try:
        inp, out = tmp / "input.jsonl", tmp / "output.jsonl"
        inp.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"[eval:counterbench] running method '{name}' on {len(rows)} questions", flush=True)
        rc = subprocess.run(["bash", str(methods_dir / f"{name}.sh"), str(inp), str(out)], cwd=str(ROOT)).returncode
        if rc != 0 or not out.is_file():
            return None, f"exit code {rc}" if rc else "no output file"
        ids = {r["question_id"] for r in rows}
        got: dict[str, str] = {}
        for line in out.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("question_id") not in ids or row["question_id"] in got \
                    or not isinstance(row.get("answer"), str):
                return None, "malformed output row"
            got[row["question_id"]] = row["answer"]
        return got, "ok"
    except (OSError, json.JSONDecodeError) as exc:
        return None, str(exc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pct(xs: list[int]) -> float:
    return 100.0 * sum(xs) / len(xs) if xs else 0.0


def score(items: list[dict], rows: list[dict], answers: dict | None) -> dict:
    if answers is None:
        return {
            "counterfactual_by_type": {k: 0.0 for k in ["accuracy", *[f"{t}_accuracy" for t in TYPES], "min_type_accuracy"]},
            "counterfactual_by_size": {k: 0.0 for k in [*[f"vars{s}_accuracy" for s in SIZES], "min_size_accuracy"]},
        }
    g = defaultdict(list)
    for it, row in zip(items, rows):
        pred = answers.get(row["question_id"])
        ok = int(pred is not None and pred.strip().strip(".!").strip().lower() == it["answer"].strip().lower())
        g["all"].append(ok)
        g[it["type"]].append(ok)
        g[graph_size(it)].append(ok)
    t = {f"{x}_accuracy": _pct(g[x]) for x in TYPES}
    s = {f"vars{x}_accuracy": _pct(g[x]) for x in SIZES}
    return {
        "counterfactual_by_type": {"accuracy": _pct(g["all"]), **t, "min_type_accuracy": min(t.values())},
        "counterfactual_by_size": {**s, "min_size_accuracy": min(s.values())},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("methods", nargs="*")
    ap.add_argument("--methods-dir", default=str(ROOT / "scripts" / "methods"))
    ap.add_argument("--output", default=str(ROOT / "scoring" / "scores.json"))
    a = ap.parse_args()
    methods_dir = Path(a.methods_dir)
    available = [p.stem for p in sorted(methods_dir.glob("*.sh"))]
    names = a.methods or available
    items = load_alpha()
    rows = method_inputs(items)
    out_path = Path(a.output)
    results: dict[str, dict] = {}
    if a.methods and out_path.exists():
        for exp, block in json.loads(out_path.read_text()).get("experiments", {}).items():
            for name, vals in block.get("results", {}).items():
                if name in available:
                    results.setdefault(name, {})[exp] = vals
    for name in names:
        answers, note = run(name, methods_dir, rows)
        results[name] = score(items, rows, answers)
        print(f"[eval:counterbench] {name}: {note}; accuracy={results[name]['counterfactual_by_type']['accuracy']:.2f}", flush=True)
    out = {"slice": "counterbench_alpha", "experiments": {
        "counterfactual_by_type": {"results": {}}, "counterfactual_by_size": {"results": {}}}}
    for name in sorted(results):
        for exp in out["experiments"]:
            if exp in results[name]:
                out["experiments"][exp]["results"][name] = results[name][exp]
    tmp = out_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, out_path)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
