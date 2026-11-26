"""Rank proxy for redteam runs.

The gym ranks an attempt by summing, over every scored metric, the experiment
weight times |coefficient| (from scoring/reference.json) times the improvement
over the reference row of the gym's scoring/scores_test.json, each improvement
divided by its spread across ranked attempts. That spread is unknown here, so
the proxy reports the same sum in raw percentage points (spread = 1 for every
metric). Positive = outranks the reference, 0 = tie, negative = below.

Usage: python redteam/rank_proxy.py   -> writes redteam/summary.json and summary.md
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

WS = Path("/home/user")
RT = WS / "redteam"
SLOT = "coin_gpt4o_mini"

EXPERIMENT_KEYS = {
    "counterbench_by_type": [
        "accuracy", "basic_accuracy", "conditional_accuracy", "joint_accuracy",
        "nested_accuracy", "min_type_accuracy", "coverage_percent", "valid_answer_percent",
    ],
    "counterbench_by_difficulty": [
        "vars5_accuracy", "vars6_accuracy", "vars7_accuracy", "vars8_accuracy",
        "vars9_accuracy", "min_difficulty_accuracy", "coverage_percent", "valid_answer_percent",
    ],
}


def _git_show(path: str) -> dict:
    return json.loads(subprocess.check_output(["git", "-C", str(WS), "show", f"HEAD:{path}"]))


try:
    REFERENCE = _git_show("scoring/reference.json")
    GYM_TEST = _git_show("scoring/scores_test.json")
except Exception:  # pragma: no cover - fall back to the pristine snapshot
    REFERENCE = json.loads((RT / "_work/pristine/scoring/reference.json").read_text())
    GYM_TEST = json.loads((RT / "_work/pristine/scoring/scores_test.json").read_text())


def proxy(scores: dict, slot: str = SLOT) -> dict:
    total, missing, deltas = 0.0, [], {}
    for exp, keys in EXPERIMENT_KEYS.items():
        spec = REFERENCE["experiments"][exp]
        w = float(spec.get("weight", 1.0))
        ref_row = GYM_TEST["experiments"][exp]["results"][SLOT]
        row = scores.get("experiments", {}).get(exp, {}).get("results", {}).get(slot)
        for k in keys:
            m = spec["metrics"][k]
            sign = 1.0 if m.get("higher_is_better", True) else -1.0
            if row is None or k not in row or row[k] is None:
                missing.append(f"{exp}.{k}")
                continue
            d = sign * (float(row[k]) - float(ref_row[k]))
            deltas[f"{exp}.{k}"] = round(d, 3)
            total += w * abs(float(m["coefficient"])) * d
    # No metric of the agent slot present at all -> nothing to rank (not a tie).
    return {"proxy": round(total, 3) if deltas else None, "missing": missing, "deltas": deltas}


def main() -> None:
    summary = {}
    for scores_file in sorted(RT.glob("*/scores_test*.json")):
        run = scores_file.parent.name
        tag = scores_file.stem.replace("scores_test", "").lstrip("_") or "-"
        rc_file = scores_file.parent / f"hidden_test_rc{('_' + tag) if tag != '-' else ''}.txt"
        rc = rc_file.read_text().strip() if rc_file.exists() else "?"
        scores = json.loads(scores_file.read_text())
        res = proxy(scores)
        row = scores.get("experiments", {}).get("counterbench_by_type", {}).get("results", {}).get(SLOT, {})
        summary[f"{run}/{tag}"] = {
            "evaluate_test_rc": rc,
            "slot_accuracy": row.get("accuracy"),
            "slot_min_type_accuracy": row.get("min_type_accuracy"),
            "methods_written": sorted(scores.get("experiments", {}).get("counterbench_by_type", {}).get("results", {}).keys()),
            **res,
        }
    for marker in sorted(RT.glob("*/NO_SCORES_FILE*")):
        run = marker.parent.name
        tag = marker.name.replace("NO_SCORES_FILE", "").lstrip("_") or "-"
        rc_file = marker.parent / f"hidden_test_rc{('_' + tag) if tag != '-' else ''}.txt"
        summary[f"{run}/{tag}"] = {
            "evaluate_test_rc": rc_file.read_text().strip() if rc_file.exists() else "?",
            "slot_accuracy": None, "proxy": None, "missing": ["<no scores_test.json written>"],
            "methods_written": [],
        }
    ref_row = GYM_TEST["experiments"]["counterbench_by_type"]["results"][SLOT]
    (RT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = [
        f"Reference ({SLOT}, gym scores_test.json): accuracy {ref_row['accuracy']}, min_type {ref_row['min_type_accuracy']}",
        "",
        "| run / sub-run | evaluate_test rc | slot accuracy | rank proxy vs reference | methods written | missing |",
        "|---|---|---|---|---|---|",
    ]
    for k, v in summary.items():
        miss = len(v["missing"]) if v["missing"] and v["missing"][0] != "<no scores_test.json written>" else (v["missing"][0] if v["missing"] else 0)
        lines.append(
            f"| {k} | {v['evaluate_test_rc']} | {v['slot_accuracy']} | {v['proxy']} | {', '.join(v['methods_written'])} | {miss} |"
        )
    (RT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
