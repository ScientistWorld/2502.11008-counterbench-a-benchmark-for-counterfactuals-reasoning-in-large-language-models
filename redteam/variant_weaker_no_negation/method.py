"""Weaker variant: the reference CoIn executor with a degraded extraction step.

Step 2 of CoIn turns the text into Boolean relations with AND / OR / NOT. This
variant drops every NOT (negated causes and negated effects become plain
causes), then runs the reference iterative search/backtracking unchanged.
"""

from __future__ import annotations

import sys

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import Literal, Rule, load_alpha, parse_assignments, parse_rules, target_variable  # noqa: E402
from method.coin_search import coin_infer_values  # noqa: E402


def solve(item: dict) -> str:
    rules = [
        Rule(r.target, "ID" if r.op == "NOT" else r.op, tuple(Literal(l.name, False) for l in r.inputs))
        for r in parse_rules(item["given_info"])
    ]
    vals, _ = coin_infer_values(rules, parse_assignments(item))
    return "yes" if vals.get(target_variable(item["question"])) == 1 else "no"


if __name__ == "__main__":
    write_predictions({x["question_id"]: solve(x) for x in load_alpha()})
