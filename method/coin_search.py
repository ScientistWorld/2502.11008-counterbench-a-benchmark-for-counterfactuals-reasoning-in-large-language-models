"""CoIn search and backtracking over parsed CounterBench causal rules."""

from __future__ import annotations

from collections.abc import Iterable

from data.counterbench import (
    Literal,
    Rule,
    parse_assignments,
    parse_interventions,
    parse_observations,
    parse_rules,
    root_variables,
    target_variable,
)


def literal_value(lit: Literal, values: dict[str, int]) -> int | None:
    if lit.name not in values:
        return None
    val = values[lit.name]
    return 1 - val if lit.negated else val


def infer_rule(rule: Rule, values: dict[str, int]) -> int | None:
    vals = [literal_value(lit, values) for lit in rule.inputs]
    if rule.op == "AND":
        if any(v == 0 for v in vals):
            return 0
        if any(v is None for v in vals):
            return None
        return 1
    if rule.op == "OR":
        if any(v == 1 for v in vals):
            return 1
        if any(v is None for v in vals):
            return None
        return 0
    if any(v is None for v in vals):
        return None
    ivals = [int(v) for v in vals]
    if rule.op == "ID":
        return ivals[0]
    if rule.op == "NOT":
        return 1 - ivals[0]
    raise ValueError(rule.op)


def coin_infer_values(rules: Iterable[Rule], known: dict[str, int]) -> tuple[dict[str, int], list[str]]:
    """Iteratively infer event values and backtrack to unresolved dependencies.

    This is the executable version of Algorithm 1: maintain the known set N,
    scan candidate events through causal relations R, add newly inferred values,
    and repeat until no unresolved candidate can be advanced.
    """
    values = dict(known)
    trace: list[str] = [f"{k}={v}" for k, v in sorted(values.items())]
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule.target in values:
                continue
            val = infer_rule(rule, values)
            if val is not None:
                values[rule.target] = val
                rhs = f" {rule.op} ".join(("not " if lit.negated else "") + lit.name for lit in rule.inputs)
                trace.append(f"{rule.target} = {rhs} -> {val}")
                changed = True
    return values, trace


def solve_item_no_abduction(item: dict) -> tuple[str, dict[str, int], list[str]]:
    rules = parse_rules(item["given_info"])
    known = parse_assignments(item)
    values, trace = coin_infer_values(rules, known)
    target = target_variable(item["question"])
    if target not in values:
        return "incomprehensible", values, trace
    return "yes" if values[target] == 1 else "no", values, trace


def solve_item_with_abduction(item: dict) -> tuple[str, dict[str, int], list[str]]:
    """Extend CoIn to observation-conditioned examples by abduction-action-prediction."""
    rules = parse_rules(item["given_info"])
    observations = parse_observations(item["given_info"])
    interventions = parse_interventions(item["question"])
    roots = root_variables(rules, item["given_info"])
    target = target_variable(item["question"])
    if not observations or not roots:
        return solve_item_no_abduction(item)

    traces: list[str] = [
        "abduction: roots="
        + (", ".join(roots) or "none")
        + "; observations="
        + (", ".join(f"{k}={v}" for k, v in sorted(observations.items())) or "none")
    ]
    candidates: list[dict[str, int]] = []
    for mask in range(1 << len(roots)):
        context = {root: (mask >> i) & 1 for i, root in enumerate(roots)}
        observed_world, obs_trace = coin_infer_values(rules, context)
        if all(observed_world.get(k) == v for k, v in observations.items()):
            candidates.append(context)
            traces.append(
                "consistent context "
                + ", ".join(f"{k}={v}" for k, v in sorted(context.items()))
                + " via "
                + "; ".join(obs_trace)
            )

    target_values: set[int] = set()
    final_values: dict[str, int] = {}
    for context in candidates:
        counterfactual_known = dict(context)
        counterfactual_known.update(interventions)
        values, pred_trace = coin_infer_values(rules, counterfactual_known)
        final_values = values
        if target in values:
            target_values.add(values[target])
        traces.append(
            "action/prediction from "
            + ", ".join(f"{k}={v}" for k, v in sorted(counterfactual_known.items()))
            + ": "
            + "; ".join(pred_trace)
        )

    if len(target_values) == 1:
        value = next(iter(target_values))
        return "yes" if value == 1 else "no", final_values, traces
    return "incomprehensible", final_values, traces


def solve_item(item: dict) -> tuple[str, dict[str, int], list[str]]:
    if item.get("type") == "backdoor":
        return solve_item_with_abduction(item)
    return solve_item_no_abduction(item)
