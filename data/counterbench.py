"""CounterBench loading and deterministic SCM utilities.

The dataset uses a constrained natural-language grammar.  These utilities
turn each question into Boolean structural rules that can be used by baselines,
oracles, and validators without importing the paper method.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DATA_DIR = Path(__file__).resolve().parent
DOWNLOADS = DATA_DIR / "downloads"
ALPHA_FILE = DOWNLOADS / "data_balanced_alpha_V1.json"


@dataclass(frozen=True)
class Literal:
    name: str
    negated: bool = False


@dataclass(frozen=True)
class Rule:
    target: str
    op: str
    inputs: tuple[Literal, ...]


def load_alpha(path: Path = ALPHA_FILE) -> list[dict]:
    with path.open() as f:
        return json.load(f)


def full_prompt(item: dict) -> str:
    return f"{item['given_info'].strip()} {item['question'].strip()}".strip()


def normalize_answer(text: str | None) -> str:
    if text is None:
        return "incomprehensible"
    text = text.strip().lower()
    if not text:
        return "incomprehensible"
    first = re.match(r"^\W*(yes|no)\b", text)
    if first:
        return first.group(1)
    found = re.findall(r"\b(yes|no)\b", text)
    return found[-1] if len(set(found[-2:])) == 1 and found else "incomprehensible"


def variable_count(item: dict) -> int:
    names = set()
    for rule in parse_rules(item["given_info"]):
        names.add(rule.target)
        names.update(lit.name for lit in rule.inputs)
    names.update(parse_assignments(item))
    return len(names)


def _strip_period(text: str) -> str:
    return text.strip().strip(".").strip()


def _parse_literal(text: str) -> Literal:
    text = _strip_period(text)
    if text.lower().startswith("not "):
        return Literal(text[4:].strip(), True)
    return Literal(text, False)


def _split_terms(text: str, operator: str) -> list[str]:
    if operator == "AND":
        text = re.sub(r"\s+together$", "", text.strip())
        return [p.strip() for p in re.split(r"\s+and\s+", text) if p.strip()]
    if operator == "OR":
        return [p.strip() for p in re.split(r"\s+or\s+", text) if p.strip()]
    return [text.strip()]


def _effect_terms(text: str) -> list[str]:
    text = _strip_period(text)
    return [p.strip() for p in re.split(r"\s+and\s+", text) if p.strip()]


def _relation_text(given_info: str) -> str:
    text = given_info.strip()
    if "We know that " in text:
        text = text.split("We know that ", 1)[1]
    text = re.split(r"\.\s*We observed\b", text, maxsplit=1)[0]
    return _strip_period(text)


def parse_rules(given_info: str) -> list[Rule]:
    """Parse CounterBench causal statements into Boolean equations.

    Supports the grammar used by the released alpha dataset: unary causes,
    negated causes/effects, AND/together causes, OR causes, and one source
    producing multiple effects.
    """
    relation = _relation_text(given_info)
    parts = [p.strip() for p in re.split(r",\s*(?:and\s+)?", relation) if p.strip()]
    rules: list[Rule] = []
    last_inputs: tuple[Literal, ...] | None = None
    last_op = "ID"

    for part in parts:
        m = re.match(r"(.+?)\s+causes?\s+(.+)$", part)
        if not m:
            if last_inputs is not None:
                # OCR/dataset grammar occasionally has "A causes B, and C".
                for effect in _effect_terms(part):
                    lit = _parse_literal(effect)
                    inp = last_inputs[0] if len(last_inputs) == 1 else Literal("__compound__")
                    if len(last_inputs) == 1:
                        rules.append(Rule(lit.name, "NOT" if lit.negated ^ inp.negated else "ID", (Literal(inp.name),)))
                    else:
                        inputs = tuple(Literal(x.name, x.negated ^ lit.negated) for x in last_inputs)
                        rules.append(Rule(lit.name, last_op, inputs))
            continue

        lhs, rhs = m.group(1).strip(), m.group(2).strip()
        if " together" in lhs or re.search(r"\s+and\s+", lhs):
            op = "AND"
        elif re.search(r"\s+or\s+", lhs):
            op = "OR"
        else:
            op = "ID"
        inputs = tuple(_parse_literal(t) for t in _split_terms(lhs, op))
        last_inputs, last_op = inputs, op

        for effect in _effect_terms(rhs):
            out = _parse_literal(effect)
            if op == "ID" and len(inputs) == 1:
                inp = inputs[0]
                rules.append(Rule(out.name, "NOT" if out.negated ^ inp.negated else "ID", (Literal(inp.name),)))
            else:
                adjusted = tuple(Literal(x.name, x.negated ^ out.negated) for x in inputs)
                rules.append(Rule(out.name, op, adjusted))
    return rules


def _parse_observed(given_info: str) -> dict[str, int]:
    observed: dict[str, int] = {}
    for obs in re.findall(r"We observed\s+([^\.]+)", given_info):
        obs = obs.strip()
        for piece in re.split(r"\s+and\s+", obs):
            lit = _parse_literal(piece)
            observed[lit.name] = 0 if lit.negated else 1
    return observed


def _parse_question_assignments(question: str) -> dict[str, int]:
    q = question.strip().rstrip("?")
    assignments: dict[str, int] = {}
    if " if " in q:
        after = q.split(" if ", 1)[1]
        after = re.sub(r"\s+instead of\s+.+$", "", after)
        for piece in re.split(r"\s+and\s+", after):
            lit = _parse_literal(piece)
            assignments[lit.name] = 0 if lit.negated else 1
    if q.lower().startswith("assume "):
        assume = q.split(",", 1)[0].replace("Assume ", "", 1)
        lit = _parse_literal(assume)
        assignments[lit.name] = 0 if lit.negated else 1
        m = re.search(r"further suppose\s+(.+?)\.\s*Would", question)
        if m:
            lit = _parse_literal(m.group(1))
            assignments[lit.name] = 0 if lit.negated else 1
    return assignments


def parse_assignments(item: dict) -> dict[str, int]:
    values = _parse_observed(item["given_info"])
    values.update(_parse_question_assignments(item["question"]))
    return values


def target_variable(question: str) -> str:
    m = re.search(r"Would\s+(.+?)\s+occur", question)
    if not m:
        raise ValueError(f"Cannot find target in question: {question}")
    return m.group(1).strip()


def _literal_value(lit: Literal, values: dict[str, int]) -> int | None:
    if lit.name not in values:
        return None
    val = values[lit.name]
    return 1 - val if lit.negated else val


def evaluate_rule(rule: Rule, values: dict[str, int]) -> int | None:
    vals = [_literal_value(lit, values) for lit in rule.inputs]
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


def infer_values(rules: Iterable[Rule], known: dict[str, int]) -> tuple[dict[str, int], list[str]]:
    values = dict(known)
    trace: list[str] = [f"{k}={v}" for k, v in sorted(values.items())]
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule.target in values:
                continue
            val = evaluate_rule(rule, values)
            if val is not None:
                values[rule.target] = val
                rhs = f" {rule.op} ".join(("not " if lit.negated else "") + lit.name for lit in rule.inputs)
                trace.append(f"{rule.target} = {rhs} -> {val}")
                changed = True
    return values, trace


def solve_item(item: dict) -> tuple[str, dict[str, int], list[str]]:
    rules = parse_rules(item["given_info"])
    known = parse_assignments(item)
    values, trace = infer_values(rules, known)
    target = target_variable(item["question"])
    if target not in values:
        return "incomprehensible", values, trace
    return "yes" if values[target] == 1 else "no", values, trace
