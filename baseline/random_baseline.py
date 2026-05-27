"""Deterministic balanced random baseline for CounterBench."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from data.counterbench import full_prompt, load_alpha, variable_count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/downloads/data_balanced_alpha_V1.json")
    parser.add_argument("--output-dir", default="outputs/random_baseline")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    data = load_alpha(Path(args.dataset))
    if args.limit:
        data = data[: args.limit]
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "predictions.jsonl").open("w") as f:
        for item in data:
            pred = "yes" if rng.random() < 0.5 else "no"
            f.write(
                json.dumps(
                    {
                        "question_id": item["question_id"],
                        "type": item["type"],
                        "difficulty": variable_count(item),
                        "gold": item["answer"],
                        "prediction": pred,
                        "response": pred,
                        "prompt": full_prompt(item),
                        "method": "random",
                    }
                )
                + "\n"
            )
    print(f"Wrote {len(data)} predictions to {out_dir / 'predictions.jsonl'}")


if __name__ == "__main__":
    main()

