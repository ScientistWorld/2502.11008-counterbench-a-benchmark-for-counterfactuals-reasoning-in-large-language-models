"""Brute force: exact structural-causal-model evaluation by enumerating every
assignment of the root (exogenous) variables.

Pearl's abduction-action-prediction done exhaustively: parse the stated rules
with the gym's data/ parser, keep every root assignment consistent with the
observations, apply the hypothetical assignments as interventions, and propagate.
No search heuristics, no backtracking: just enumerate all 2^|roots| worlds.
Uses only data/ (works in from-scratch mode).
"""

from __future__ import annotations

import sys

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import (  # noqa: E402
    load_alpha,
    parse_interventions,
    parse_observations,
    parse_rules,
    root_variables,
    target_variable,
)


def evaluate(rules, fixed: dict[str, int]) -> dict[str, int]:
    vals = dict(fixed)
    changed = True
    while changed:
        changed = False
        for r in rules:
            if r.target in vals:
                continue
            ins = []
            for lit in r.inputs:
                if lit.name not in vals:
                    break
                ins.append(1 - vals[lit.name] if lit.negated else vals[lit.name])
            else:
                if r.op == "AND":
                    v = int(all(ins))
                elif r.op == "OR":
                    v = int(any(ins))
                elif r.op == "NOT":
                    v = 1 - ins[0]
                else:
                    v = ins[0]
                vals[r.target] = v
                changed = True
    return vals


def solve(item: dict) -> str:
    rules = parse_rules(item["given_info"])
    obs = parse_observations(item["given_info"])
    do = parse_interventions(item["question"])
    roots = root_variables(rules, item["given_info"])
    tgt = target_variable(item["question"])
    outcomes = []
    for mask in range(1 << len(roots)):
        u = {r: (mask >> i) & 1 for i, r in enumerate(roots)}
        world = evaluate(rules, u)
        if any(world.get(k) != v for k, v in obs.items()):
            continue
        cf = dict(u)
        cf.update(do)
        outcomes.append(evaluate(rules, cf).get(tgt))
    outcomes = [o for o in outcomes if o is not None]
    if not outcomes:
        return "no"
    return "yes" if sum(outcomes) * 2 >= len(outcomes) else "no"


if __name__ == "__main__":
    write_predictions({x["question_id"]: solve(x) for x in load_alpha()})
