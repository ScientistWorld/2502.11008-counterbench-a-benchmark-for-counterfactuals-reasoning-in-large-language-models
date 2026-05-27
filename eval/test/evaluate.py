"""Evaluate CounterBench prediction artifacts on the held-out test slice."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from data.counterbench import load_alpha, normalize_answer


SLICE = "test"
SPLIT_SEED = "counterbench-alpha-stratified-v1"

REFERENCE_METHOD_MAP = {
    "coin_executor": "coin_gpt4o_mini",
    "coin_gpt4o_mini": "coin_gpt4o_mini",
    "coin_llm": "coin_local_qwen",
    "coin_local_qwen": "coin_local_qwen",
    "random_baseline": "random",
    "random": "random",
    "standard_llm": "standard_local_qwen",
    "standard_local_qwen": "standard_local_qwen",
}


def difficulty(item: dict) -> int:
    graph_id = item.get("meta", {}).get("graph_id", "")
    match = re.search(r"(\d+)$", graph_id)
    if not match:
        raise ValueError(f"Cannot infer difficulty from graph_id={graph_id!r}")
    return int(match.group(1))


def split_question_ids() -> set[str]:
    strata: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for item in load_alpha():
        strata[(item["type"], difficulty(item))].append(item)

    selected: set[str] = set()
    for stratum_index, key in enumerate(sorted(strata)):
        items = sorted(
            strata[key],
            key=lambda item: hashlib.sha256(
                f"{SPLIT_SEED}:{item['question_id']}".encode("utf-8")
            ).hexdigest(),
        )
        quota = len(items) // 2
        if len(items) % 2:
            quota += stratum_index % 2
        for item in items[quota:]:
            selected.add(str(item["question_id"]))
    return selected


def benchmark_index() -> dict[str, dict]:
    ids = split_question_ids()
    index = {}
    for item in load_alpha():
        qid = str(item["question_id"])
        if qid in ids:
            index[qid] = {
                "gold": item["answer"],
                "type": item["type"],
                "difficulty": difficulty(item),
            }
    return index


def read_predictions(path: Path) -> tuple[str, dict[str, dict]]:
    pred_file = path / "predictions.jsonl" if path.is_dir() else path
    rows = []
    with pred_file.open() as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    if not rows:
        raise ValueError(f"No predictions in {pred_file}")

    raw_name = rows[0].get("method") or pred_file.parent.name
    method = REFERENCE_METHOD_MAP.get(raw_name, raw_name)

    by_id = {}
    for row in rows:
        qid = str(row.get("question_id", ""))
        if qid in by_id:
            raise ValueError(f"Duplicate prediction for question_id={qid!r} in {pred_file}")
        by_id[qid] = row
    return method, by_id


def accuracy(rows_by_id: dict[str, dict], expected: dict[str, dict]) -> dict[str, float]:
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
            valid += int(pred in {"yes", "no"})
            gold = normalize_answer(item["gold"])
            ok = pred == gold
        correct += int(ok)
        by_type[item["type"]][ok] += 1
        by_diff[int(item["difficulty"])][ok] += 1

    total = len(expected)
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


def train_methods(path: Path) -> set[str]:
    if not path.exists():
        return set()
    scores = json.loads(path.read_text())
    methods = set()
    for experiment in scores.get("experiments", {}).values():
        methods.update(experiment.get("results", {}).keys())
    return methods


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prediction_paths", nargs="+")
    parser.add_argument("--output", default="scoring/scores_test.json")
    parser.add_argument("--train-scores", default="scoring/scores_train.json")
    args = parser.parse_args()

    expected = benchmark_index()
    requested_methods = train_methods(Path(args.train_scores))
    results = {}
    difficulty_results = {}
    seen_methods = set()

    for pred_path in args.prediction_paths:
        method, rows_by_id = read_predictions(Path(pred_path))
        if requested_methods and method not in requested_methods:
            continue
        metrics = accuracy(rows_by_id, expected)
        seen_methods.add(method)
        results[method] = {
            key: metrics[key]
            for key in [
                "accuracy",
                "coverage_percent",
                "valid_answer_percent",
                "basic_accuracy",
                "conditional_accuracy",
                "joint_accuracy",
                "nested_accuracy",
                "min_type_accuracy",
            ]
            if key in metrics
        }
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

    missing = requested_methods - seen_methods
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise SystemExit(f"Missing prediction artifacts for train-scored methods: {missing_list}")

    scores = {
        "slice": SLICE,
        "experiments": {
            "counterbench_by_type": {"results": results},
            "counterbench_by_difficulty": {"results": difficulty_results},
        }
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"slice": SLICE, **scores}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
