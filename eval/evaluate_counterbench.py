"""Evaluate CounterBench prediction artifacts."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from data.counterbench import normalize_answer


REFERENCE_METHOD_MAP = {
    "coin_executor": "coin_gpt4o_mini",
    "coin_gpt4o_mini": "coin_gpt4o_mini",
    "random_baseline": "random",
    "random": "random",
    "standard_local_qwen": "standard_local_qwen",
    "coin_local_qwen": "coin_local_qwen",
}


def read_predictions(path: Path) -> list[dict]:
    pred_file = path / "predictions.jsonl" if path.is_dir() else path
    rows = []
    with pred_file.open() as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def accuracy(rows: list[dict]) -> dict[str, float]:
    total = len(rows)
    correct = 0
    incomprehensible = 0
    by_type: dict[str, Counter] = defaultdict(Counter)
    by_diff: dict[int, Counter] = defaultdict(Counter)
    for row in rows:
        pred = normalize_answer(row.get("prediction") or row.get("response"))
        gold = normalize_answer(row.get("gold"))
        ok = pred == gold
        correct += int(ok)
        incomprehensible += int(pred == "incomprehensible")
        by_type[row["type"]][ok] += 1
        by_diff[int(row.get("difficulty", 0))][ok] += 1

    metrics = {
        "accuracy": 100.0 * correct / total,
        "coverage_percent": 100.0 * total / 1000.0,
    }
    for typ in ["basic", "conditional", "joint", "nested"]:
        if typ in by_type:
            c = by_type[typ]
            metrics[f"{typ}_accuracy"] = 100.0 * c[True] / sum(c.values())
    for diff in [5, 6, 7, 8, 9]:
        if diff in by_diff:
            c = by_diff[diff]
            metrics[f"vars{diff}_accuracy"] = 100.0 * c[True] / sum(c.values())
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prediction_paths", nargs="+")
    parser.add_argument("--output", default="scoring/scores.json")
    args = parser.parse_args()

    results = {}
    difficulty_results = {}
    for pred_path in args.prediction_paths:
        path = Path(pred_path)
        rows = read_predictions(path)
        if not rows:
            raise ValueError(f"No predictions in {pred_path}")
        raw_name = rows[0].get("method") or path.parent.name
        method = REFERENCE_METHOD_MAP.get(raw_name, raw_name)
        metrics = accuracy(rows)
        main_metrics = {
            "accuracy": metrics["accuracy"],
            "coverage_percent": metrics["coverage_percent"],
        }
        for typ in ["basic", "conditional", "joint", "nested"]:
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
                "coverage_percent",
            ]
            if key in metrics
        }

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
