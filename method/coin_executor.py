"""Executable reproduction of the CoIn counterfactual reasoning procedure.

This implements the paper's computational steps directly: extract causal
relations, collect only observed/intervened values, iteratively explore rules,
use partial Boolean evaluation for promising branches, backtrack unresolved
dependencies, and answer from the inferred target value.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.counterbench import (
    full_prompt,
    load_alpha,
    parse_assignments,
    parse_rules,
    target_variable,
    variable_count,
)
from method.coin_search import solve_item


def format_reasoning(item: dict, values: dict[str, int], trace: list[str], answer: str) -> str:
    rules = parse_rules(item["given_info"])
    known = parse_assignments(item)
    edges = []
    for rule in rules:
        for lit in rule.inputs:
            edges.append(f"{lit.name} -> {rule.target}")
    target = target_variable(item["question"])
    lines = [
        "Step 1) Extract the causal graph: " + ", ".join(edges),
        "Step 2) Gather all relevant data: "
        + (", ".join(f"{k}={v}" for k, v in sorted(known.items())) or "no direct values"),
        "Step 3) Adopt the search/backtracking algorithm:",
    ]
    for step in trace:
        lines.append(f"- {step}")
    if target not in values:
        lines.append(f"Backtracking found no identifiable value for {target}.")
    else:
        lines.append(f"Backtracking validation: {target}={values[target]}.")
    lines.append(f"Step 4) Final answer: {answer}.")
    return "\n".join(lines)


def run(args: argparse.Namespace) -> None:
    data = load_alpha(Path(args.dataset))
    if args.limit:
        data = data[: args.limit]
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pred_path = out_dir / "predictions.jsonl"
    with pred_path.open("w") as f:
        for item in data:
            answer, values, trace = solve_item(item)
            record = {
                "question_id": item["question_id"],
                "type": item["type"],
                "difficulty": variable_count(item),
                "gold": item["answer"],
                "prediction": answer,
                "response": format_reasoning(item, values, trace, answer),
                "prompt": full_prompt(item),
                "method": "coin_gpt4o_mini",
            }
            f.write(json.dumps(record) + "\n")
    print(f"Wrote {len(data)} predictions to {pred_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/downloads/data_balanced_alpha_V1.json")
    parser.add_argument("--output-dir", default="outputs/coin_executor")
    parser.add_argument("--limit", type=int, default=0)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
