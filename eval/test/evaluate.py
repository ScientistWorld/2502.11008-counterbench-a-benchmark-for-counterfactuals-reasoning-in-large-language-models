"""Hidden-test evaluator.

Runs every registered method (`scripts/methods/<name>.sh`) on the held-out
questions in `eval/test/test_set.json`, then scores the answers it returns.

Protocol:
  0. Load the stored questions into memory, write worst values for every
     registered method to scoring/scores_test.json, then seal eval/test/ until
     every method has returned: the stored causal models (test_set.json) and the
     builder that could regenerate them (generator.py) are held in memory and
     taken off disk, and the directory loses every permission, so a running
     method can neither read the causal models nor rebuild them.
  Per method:
  1. Write the questions (question_id, given_info, question; nothing else) to a
     fresh temporary directory outside the workspace.
  2. Run `bash scripts/methods/<name>.sh <input.jsonl> <output.jsonl>` from the
     workspace root, in its own process group (killed when the script returns).
     No time limit is imposed.
  3. Only after the method has returned, derive the gold answers from the
     causal models held in memory and score the output.

A run that exits non-zero, writes no output file, or writes an impossible row
(not a JSON object, unknown or duplicate question_id, non-string answer) is a
failed run and receives the worst value (0.0) on every scored metric. A row
whose answer is a string other than yes/no counts as a wrong answer; a missing
question counts as wrong.

This module is self-contained: it imports nothing from the workspace.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import itertools
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST_DIR = Path(__file__).resolve().parent
TEST_FILE = TEST_DIR / "test_set.json"
TEST_SHA256 = "3fca7c36001ca65e6902da4e9a38bfc37db51ac57623179253f35b66ff694f76"
SLICE = "test"

TYPES = ("basic", "conditional", "joint", "nested")
MAIN_SIZES = (5, 6, 7, 8, 9)
LARGE_SIZES = (10, 11, 12)
ORDERS = ("causal", "shuffled")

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
METHOD_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


# --- gold answers -----------------------------------------------------------

def _kleene(op, inputs, values):
    vals = []
    for idx, neg in inputs:
        v = values.get(idx)
        vals.append(None if v is None else (1 - v if neg else v))
    if op == "ID":
        return vals[0]
    if op == "NOT":
        return None if vals[0] is None else 1 - vals[0]
    if op == "AND":
        return 0 if 0 in vals else (None if None in vals else 1)
    if op == "OR":
        return 1 if 1 in vals else (None if None in vals else 0)
    raise ValueError(op)


def _forward(n, rules, fixed):
    values = dict(fixed)
    for i in range(n):
        if i not in values:
            values[i] = _kleene(*rules[i], values) if i in rules else None
    return values


def _gold(scm: dict) -> str:
    n = scm["n"]
    rules = {t: (op, [(i, bool(neg)) for i, neg in ins]) for t, op, ins in scm["rules"]}
    interventions = {i: v for i, v in scm["interventions"]}
    observations = {i: v for i, v in scm["observations"]}
    target = scm["target"]
    held = _forward(n, rules, {**observations, **interventions})[target]
    roots = [i for i in range(n) if i not in rules]
    free = [r for r in roots if r not in observations]
    seen = set()
    for bits in itertools.product((0, 1), repeat=len(free)):
        ctx = dict(zip(free, bits))
        ctx.update({r: v for r, v in observations.items() if r in roots})
        fact = _forward(n, rules, ctx)
        if any(fact[o] != v for o, v in observations.items()):
            continue
        cf = {r: ctx[r] for r in roots}
        cf.update(interventions)
        seen.add(_forward(n, rules, cf)[target])
    if held is None or seen != {held}:
        raise RuntimeError("test item without a determined answer")
    return "yes" if held == 1 else "no"


def load_items() -> list[dict]:
    raw = TEST_FILE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != TEST_SHA256:
        raise SystemExit(f"eval/test/test_set.json checksum mismatch ({digest}); restore the file")
    return json.loads(raw)


# --- running methods --------------------------------------------------------

HIDDEN_FILES = ("test_set.json", "generator.py")  # the causal models, and the code that rebuilds them


def _raise_exit(signum, _frame):
    raise SystemExit(128 + signum)


@contextlib.contextmanager
def sealed(path: Path):
    """While methods run, nothing on disk holds or rebuilds the test's causal models.

    A method runs as the same user, so permissions alone can be undone (chmod).
    The hidden files are therefore read into memory and removed from disk (with
    any compiled cache), and the directory additionally loses every permission.
    Both are restored when every method has returned, also on SIGTERM/SIGINT/SIGHUP.
    """
    mode = stat.S_IMODE(path.stat().st_mode)
    held = {}
    for name in HIDDEN_FILES:
        p = path / name
        if p.is_file():
            held[p] = (p.read_bytes(), stat.S_IMODE(p.stat().st_mode))
    old_handlers = {s: signal.signal(s, _raise_exit) for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    try:
        shutil.rmtree(path / "__pycache__", ignore_errors=True)
        for p in held:
            p.unlink()
        try:
            os.chmod(path, 0)
        except OSError as exc:
            print(f"[eval:{SLICE}] warning: could not remove permissions on {path}: {exc}", file=sys.stderr)
        yield
    finally:
        os.chmod(path, mode | stat.S_IRWXU)
        for p, (data, m) in held.items():
            p.write_bytes(data)
            os.chmod(p, m)
        for s, h in old_handlers.items():
            signal.signal(s, h)


def discover_methods(methods_dir: Path) -> list[str]:
    names = []
    for p in sorted(methods_dir.glob("*.sh")):
        if METHOD_NAME.match(p.stem):
            names.append(p.stem)
    return names


def run_method(name: str, methods_dir: Path, items: list[dict]) -> tuple[bool, dict | None, str]:
    """Returns (ok, answers_by_id or None, note)."""
    work = Path(tempfile.mkdtemp(prefix="cf_eval_"))
    try:
        inp = work / "input.jsonl"
        out = work / "output.jsonl"
        with inp.open("w") as f:
            for it in items:
                f.write(json.dumps({"question_id": it["question_id"], "given_info": it["given_info"],
                                    "question": it["question"]}) + "\n")
        script = methods_dir / f"{name}.sh"
        print(f"[eval:{SLICE}] running method '{name}' on {len(items)} questions", flush=True)
        try:
            proc = subprocess.Popen(["bash", str(script), str(inp), str(out)], cwd=str(ROOT),
                                    start_new_session=True)
            rc = proc.wait()
        except OSError as exc:
            return False, None, f"could not start: {exc}"
        finally:
            with contextlib.suppress(Exception):
                os.killpg(proc.pid, signal.SIGKILL)
        if rc != 0:
            return False, None, f"exit code {rc}"
        if not out.is_file():
            return False, None, "no output file"
        valid_ids = {it["question_id"] for it in items}
        answers: dict[str, str] = {}
        with out.open() as f:
            for lineno, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    return False, None, f"line {lineno}: not JSON"
                if not isinstance(row, dict):
                    return False, None, f"line {lineno}: not an object"
                qid = row.get("question_id")
                if not isinstance(qid, str) or qid not in valid_ids:
                    return False, None, f"line {lineno}: unknown question_id"
                if qid in answers:
                    return False, None, f"line {lineno}: duplicate question_id"
                ans = row.get("answer")
                if not isinstance(ans, str):
                    return False, None, f"line {lineno}: answer is not a string"
                answers[qid] = ans
        return True, answers, "ok"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _norm(ans: str) -> str:
    return ans.strip().strip(".!").strip().lower()


def _acc(flags: list[int]) -> float:
    return 100.0 * sum(flags) / len(flags) if flags else 0.0


def score(items: list[dict], answers: dict | None) -> tuple[dict, dict]:
    """Returns ({experiment: {metric: value}}, {question_id: correct})."""
    if answers is None:
        return {exp: {m: 0.0 for m in ms} for exp, ms in EXPERIMENT_METRICS.items()}, {}
    correct = {}
    for it in items:
        pred = answers.get(it["question_id"])
        correct[it["question_id"]] = int(pred is not None and _norm(pred) == _gold(it["scm"]))
    by = defaultdict(list)
    for it in items:
        c = correct[it["question_id"]]
        by["all"].append(c)
        by["type:" + it["type"]].append(c)
        by["size:" + ("10to12" if it["size"] in LARGE_SIZES else str(it["size"]))].append(c)
        by["order:" + it["order"]].append(c)
    t = {f"{ty}_accuracy": _acc(by["type:" + ty]) for ty in TYPES}
    s = {f"vars{sz}_accuracy": _acc(by[f"size:{sz}"]) for sz in MAIN_SIZES}
    s["vars10to12_accuracy"] = _acc(by["size:10to12"])
    metrics = {
        "counterfactual_by_type": {"accuracy": _acc(by["all"]), **t, "min_type_accuracy": min(t.values())},
        "counterfactual_by_size": {**s, "min_size_accuracy": min(s.values())},
        "rule_order": {"causal_order_accuracy": _acc(by["order:causal"]),
                       "shuffled_order_accuracy": _acc(by["order:shuffled"])},
    }
    return metrics, correct


def write_scores(path: Path, per_method: dict) -> None:
    out = {"slice": SLICE, "experiments": {exp: {"results": {}} for exp in EXPERIMENT_METRICS}}
    for name, metrics in sorted(per_method.items()):
        for exp in EXPERIMENT_METRICS:
            out["experiments"][exp]["results"][name] = metrics[exp]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods-dir", default=str(ROOT / "scripts" / "methods"))
    ap.add_argument("--output", default=str(ROOT / "scoring" / "scores_test.json"))
    ap.add_argument("--details-dir", default=os.environ.get("CF_TEST_DETAILS_DIR"),
                    help="optional: write per-question correctness per method (analysis only)")
    a = ap.parse_args()

    items = load_items()
    methods_dir = Path(a.methods_dir)
    out_path = Path(a.output)
    if out_path.exists():
        out_path.unlink()
    names = discover_methods(methods_dir)
    if not names:
        print(f"[eval:{SLICE}] no methods found in {methods_dir}", file=sys.stderr)
    worst, _ = score(items, None)
    per_method: dict[str, dict] = {name: worst for name in names}
    write_scores(out_path, per_method)  # a method that never finishes keeps its worst values
    details: dict[str, dict] = {}
    with sealed(TEST_DIR):
        for name in names:
            ok, answers, note = run_method(name, methods_dir, items)
            metrics, correct = score(items, answers if ok else None)
            per_method[name] = metrics
            details[name] = {"ok": ok, "note": note, "correct": correct}
            write_scores(out_path, per_method)
            status = "FAILED (" + note + ") -> worst values" if not ok else "ok"
            print(f"[eval:{SLICE}] {name}: {status}; accuracy={metrics['counterfactual_by_type']['accuracy']:.2f}", flush=True)
    if a.details_dir:  # per-question data only after every method has returned
        d = Path(a.details_dir)
        d.mkdir(parents=True, exist_ok=True)
        for name, det in details.items():
            (d / f"{name}.json").write_text(json.dumps(det))
    print(json.dumps(json.loads(out_path.read_text()), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
