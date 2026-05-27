"""Evaluate CounterBench prediction artifacts."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from data.counterbench import load_alpha, normalize_answer, variable_count


def reference_methods(path: Path) -> set[str]:
    if not path.exists():
        return set()
    reference = json.loads(path.read_text())
    methods = set()
    for experiment in reference.get("experiments", {}).values():
        methods.update(experiment.get("results", {}).keys())
    return methods


def read_predictions(path: Path) -> list[dict]:
    pred_file = path / "predictions.jsonl" if path.is_dir() else path
    rows = []
    with pred_file.open() as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def benchmark_index() -> dict[str, dict]:
    return {
        str(item["question_id"]): {
            "gold": item["answer"],
            "type": item["type"],
            "difficulty": variable_count(item),
        }
        for item in load_alpha()
    }


def accuracy(rows: list[dict], expected: dict[str, dict]) -> dict[str, float]:
    rows_by_id = {}
    for row in rows:
        qid = str(row.get("question_id", ""))
        if qid in rows_by_id:
            raise ValueError(f"Duplicate prediction for question_id={qid!r}")
        rows_by_id[qid] = row

    total = len(expected)
    correct = 0
    answered = 0
    valid = 0
    by_type: dict[str, Counter] = defaultdict(Counter)
    by_diff: dict[int, Counter] = defaultdict(Counter)

    for qid, item in expected.items():
        row = rows_by_id.get(qid)
        ok = False
        if row is not None:
            answered += 1
            pred = normalize_answer(row.get("prediction") or row.get("response"))
            gold = normalize_answer(item["gold"])
            valid += int(pred in {"yes", "no"})
            ok = pred == gold
        correct += int(ok)
        by_type[item["type"]][ok] += 1
        by_diff[int(item["difficulty"])][ok] += 1

    metrics = {
        "accuracy": 100.0 * correct / total,
        "coverage_percent": 100.0 * answered / total,
        "valid_answer_percent": 100.0 * valid / total,
    }
    type_accuracies = []
    for typ in ["basic", "conditional", "joint", "nested"]:
        if typ in by_type:
            c = by_type[typ]
            acc = 100.0 * c[True] / sum(c.values())
            metrics[f"{typ}_accuracy"] = acc
            type_accuracies.append(acc)
    if type_accuracies:
        metrics["min_type_accuracy"] = min(type_accuracies)
    difficulty_accuracies = []
    for diff in [5, 6, 7, 8, 9]:
        if diff in by_diff:
            c = by_diff[diff]
            acc = 100.0 * c[True] / sum(c.values())
            metrics[f"vars{diff}_accuracy"] = acc
            difficulty_accuracies.append(acc)
    if difficulty_accuracies:
        metrics["min_difficulty_accuracy"] = min(difficulty_accuracies)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prediction_paths", nargs="+")
    parser.add_argument("--output", default="scoring/scores.json")
    parser.add_argument("--reference", default="scoring/reference.json")
    parser.add_argument(
        "--include-unreferenced",
        action="store_true",
        help="Include methods absent from reference.json for exploratory scoring.",
    )
    args = parser.parse_args()

    allowed_methods = set()
    if not args.include_unreferenced:
        allowed_methods = reference_methods(Path(args.reference))

    expected = benchmark_index()
    results = {}
    difficulty_results = {}
    for pred_path in args.prediction_paths:
        path = Path(pred_path)
        rows = read_predictions(path)
        if not rows:
            raise ValueError(f"No predictions in {pred_path}")
        method = rows[0].get("method") or path.parent.name
        if allowed_methods and method not in allowed_methods:
            continue
        metrics = accuracy(rows, expected)
        main_metrics = {
            "accuracy": metrics["accuracy"],
            "coverage_percent": metrics["coverage_percent"],
            "valid_answer_percent": metrics["valid_answer_percent"],
        }
        for typ in ["basic", "conditional", "joint", "nested", "min_type"]:
            key = f"{typ}_accuracy"
            if key in metrics:
                main_metrics[key] = metrics[key]
        results[method] = main_metrics
        difficulty_results[method] = {
            key: metrics[key]
            for key in [
                "vars5_accuracy",
                "vars6_accuracy",
                "vars7_accuracy",
                "vars8_accuracy",
                "vars9_accuracy",
                "min_difficulty_accuracy",
                "coverage_percent",
                "valid_answer_percent",
            ]
            if key in metrics
        }

    if not results:
        raise SystemExit("No prediction artifacts matched reference methods; use --include-unreferenced for exploratory scoring.")

    scores = {
        "experiments": {
            "counterbench_by_type": {"results": results},
            "counterbench_by_difficulty": {"results": difficulty_results},
        }
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2, sort_keys=True) + "\n")
    print(json.dumps(scores, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
