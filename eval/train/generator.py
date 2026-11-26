"""Question generator for the VISIBLE train slice.

Every question is built from a small deterministic Boolean structural causal
model (SCM) over nonsense-named events, in the style of the CounterBench
benchmark: four query families (basic, conditional, joint, nested), graphs of
5-12 events, balanced yes/no answers, rules stated either in causal order or
shuffled. The gold answer is computed exactly from the SCM.

This file is the train-side generator. It renders questions with the train
phrasing pool (which includes CounterBench's own wording). The held-out test
slice is produced by an independent generator that uses a different,
undisclosed phrasing pool and different variable names; nothing here is
shared with it.

Semantics (identical on train and test):
  * Each non-root event equals a Boolean function of its causes:
    identity, negation, AND or OR of two (possibly negated) causes.
  * Hypothetical assumptions ("if not X", "suppose not V") are interventions:
    the event is forced to the stated value and its own rule is ignored.
  * Observed events keep their observed value.  Generated questions only
    observe events that the interventions cannot affect, and only keep a
    question when holding observations fixed and full abduction-action-
    prediction give the same, determined answer.

Usage:
    python -m eval.train.generator --out eval/train/train_set.json   # rebuild the frozen file
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
from pathlib import Path

TYPES = ("basic", "conditional", "joint", "nested")
MAIN_SIZES = (5, 6, 7, 8, 9)
LARGE_SIZES = (10, 11, 12)
ORDERS = ("causal", "shuffled")
OP_WEIGHTS = (("ID", 0.45), ("NOT", 0.20), ("AND", 0.20), ("OR", 0.15))
NEGATE_INPUT_P = 0.25

TRAIN_SEED = 20251126
TRAIN_PER_CELL_MAIN = 8   # per (type, size, order) cell, sizes 5-9
TRAIN_PER_CELL_LARGE = 4  # per (type, size, order) cell, sizes 10-12

# ---------------------------------------------------------------------------
# SCM semantics
# ---------------------------------------------------------------------------


def _eval_rule(op: str, inputs: list, values: dict) -> int | None:
    vals = []
    for idx, neg in inputs:
        v = values.get(idx)
        vals.append(None if v is None else (1 - v if neg else v))
    if op == "ID":
        return vals[0]
    if op == "NOT":
        return None if vals[0] is None else 1 - vals[0]
    if op == "AND":
        if any(v == 0 for v in vals):
            return 0
        return None if any(v is None for v in vals) else 1
    if op == "OR":
        if any(v == 1 for v in vals):
            return 1
        return None if any(v is None for v in vals) else 0
    raise ValueError(op)


def propagate(n: int, rules: dict, fixed: dict) -> dict:
    """Three-valued forward evaluation; variables are indexed topologically."""
    values = dict(fixed)
    for i in range(n):
        if i in values:
            continue
        if i not in rules:
            values[i] = None
            continue
        op, inputs = rules[i]
        values[i] = _eval_rule(op, inputs, values)
    return values


def _pearl_values(n: int, rules: dict, interventions: dict, observations: dict, target: int) -> set:
    roots = [i for i in range(n) if i not in rules]
    free = [r for r in roots if r not in observations]
    out = set()
    for bits in itertools.product((0, 1), repeat=len(free)):
        ctx = dict(zip(free, bits))
        ctx.update({r: v for r, v in observations.items() if r in roots})
        factual = propagate(n, rules, ctx)
        if any(factual[o] != v for o, v in observations.items()):
            continue
        cf_fixed = {r: ctx[r] for r in roots}
        cf_fixed.update(interventions)
        out.add(propagate(n, rules, cf_fixed)[target])
    return out


def solve(n: int, rules: dict, interventions: dict, observations: dict, target: int) -> int | None:
    held = propagate(n, rules, {**observations, **interventions})[target]
    if held is None:
        return None
    if _pearl_values(n, rules, interventions, observations, target) != {held}:
        return None
    return held


# ---------------------------------------------------------------------------
# Structure sampling
# ---------------------------------------------------------------------------


def _weighted(rng: random.Random, pairs) -> str:
    r = rng.random()
    acc = 0.0
    for item, w in pairs:
        acc += w
        if r < acc:
            return item
    return pairs[-1][0]


def sample_structure(rng: random.Random, n: int, qtype: str) -> dict:
    rules: dict[int, tuple[str, list]] = {}
    roots = [0]
    observations: dict[int, int] = {}
    branch: list[int] = []
    join = None
    if qtype == "conditional":
        nonroot_obs = rng.random() < 0.5
        k = rng.randint(1, n - 3 - (1 if nonroot_obs else 0))
        roots.append(k)
        branch = [k]
        if nonroot_obs:
            rules[k + 1] = (rng.choice(("ID", "NOT")), [(k, False)])
            branch.append(k + 1)
        observations[branch[-1]] = rng.randint(0, 1)
        join = branch[-1] + 1
    for i in range(1, n):
        if i in rules or i in roots:
            continue
        if i == join:
            a = rng.choice(branch)
            b = rng.randrange(0, branch[0])
            inputs = [(a, rng.random() < NEGATE_INPUT_P), (b, rng.random() < NEGATE_INPUT_P)]
            rng.shuffle(inputs)
            rules[i] = (rng.choice(("AND", "OR")), inputs)
            continue
        op = _weighted(rng, OP_WEIGHTS)
        if i < 2 and op in ("AND", "OR"):
            op = "ID"
        p1 = i - 1 if rng.random() < 0.6 else rng.randrange(0, i)
        if op in ("ID", "NOT"):
            rules[i] = (op, [(p1, False)])
        else:
            p2 = rng.choice([j for j in range(i) if j != p1])
            inputs = [(p1, rng.random() < NEGATE_INPUT_P), (p2, rng.random() < NEGATE_INPUT_P)]
            rng.shuffle(inputs)
            rules[i] = (op, inputs)
    interventions = {0: 0}
    if qtype in ("joint", "nested"):
        v = rng.randint(1, n - 2)
        interventions[v] = 0 if rng.random() < 0.7 else 1
    return {
        "n": n,
        "rules": rules,
        "interventions": interventions,
        "observations": observations,
        "target": n - 1,
    }


# ---------------------------------------------------------------------------
# Names
# ---------------------------------------------------------------------------

_ONSETS = ["b", "bl", "br", "d", "dr", "f", "fl", "fr", "g", "gl", "gr", "k", "kl", "kr",
           "m", "n", "p", "pl", "pr", "s", "sk", "sl", "sn", "sp", "st", "t", "tr", "v", "z", "zh"]
_VOWELS = ["a", "e", "i", "o", "u"]
_CODAS = ["", "", "k", "m", "n", "p", "rt", "sk", "x", "z", "lb", "mp"]
_BANNED = {"not", "and", "nor", "both", "but", "for", "son", "pen", "fun", "gun", "dot"}


def _names(rng: random.Random, n: int) -> list[str]:
    out: list[str] = []
    while len(out) < n:
        word = rng.choice(_ONSETS) + rng.choice(_VOWELS) + rng.choice(_ONSETS) + rng.choice(_VOWELS) + rng.choice(_CODAS)
        if len(word) < 4 or word in _BANNED:
            continue
        if any(word.startswith(o.lower()) or o.lower().startswith(word) for o in out):
            continue
        out.append(word.capitalize())
    return out


# ---------------------------------------------------------------------------
# Train phrasing pool
# ---------------------------------------------------------------------------

PREAMBLES = (
    "Imagine a self-contained, hypothetical world with only the following conditions, "
    "and without any unmentioned factors or causal relationships.",
    "Consider a hypothetical world in which only the rules below hold, and every event "
    "occurs exactly when its stated conditions are met.",
)


def _lit_not(name: str, neg: bool) -> str:
    return f"not {name}" if neg else name


def _lit_absence(name: str, neg: bool) -> str:
    return f"the absence of {name}" if neg else name


def _clause(name: str, neg: bool) -> str:
    return f"{name} does not occur" if neg else f"{name} occurs"


def _cap(s: str) -> str:
    return s[0].upper() + s[1:]


def _cb_clause(rule: tuple, t: str, names: list[str], rng: random.Random) -> str:
    """CounterBench wording (one clause of a 'We know that ...' sentence)."""
    op, inputs = rule
    if op == "ID":
        return f"{names[inputs[0][0]]} causes {t}"
    if op == "NOT":
        a = names[inputs[0][0]]
        return rng.choice((f"{a} causes not {t}", f"not {a} causes {t}"))
    (ia, na), (ib, nb) = inputs
    la, lb = _lit_not(names[ia], na), _lit_not(names[ib], nb)
    if op == "AND":
        return f"{la} and {lb} together cause {t}"
    return f"{la} or {lb} causes {t}"


def _mixed_sentence(rule: tuple, t: str, names: list[str], rng: random.Random) -> str:
    op, inputs = rule
    if op == "ID":
        a = names[inputs[0][0]]
        return rng.choice((
            f"{a} causes {t}.",
            f"{a} leads to {t}.",
            f"{t} occurs if and only if {a} occurs.",
            f"{t} results from {a}.",
            f"If {a} occurs, then {t} occurs, and if {a} does not occur, neither does {t}.",
            f"{t} occurs exactly in those situations in which {a} occurs, and in no others.",
        ))
    if op == "NOT":
        a = names[inputs[0][0]]
        return rng.choice((
            f"{a} causes not {t}.",
            f"{a} prevents {t}.",
            f"{t} occurs if and only if {a} does not occur.",
            f"The absence of {a} leads to {t}.",
            f"Not {a} causes {t}.",
            f"When {a} occurs, {t} does not occur, and when {a} does not occur, {t} occurs.",
            f"{t} occurs exactly in those situations in which {a} does not occur, and in no others.",
        ))
    (ia, na), (ib, nb) = inputs
    a, b = names[ia], names[ib]
    if op == "AND":
        options = [
            f"{_cap(_lit_not(a, na))} and {_lit_not(b, nb)} together cause {t}.",
            f"{t} occurs if and only if {_clause(a, na)} and {_clause(b, nb)}.",
            f"{_cap(_lit_absence(a, na))} combined with {_lit_absence(b, nb)} leads to {t}.",
            f"{t} occurs exactly in the situation where {_clause(a, na)} and, at the same moment, {_clause(b, nb)}.",
        ]
        if not na and nb:
            options.append(f"{a} leads to {t} except when {b} occurs.")
        if na and nb:
            options.append(f"{t} occurs if and only if both {a} and {b} do not occur.")
        return rng.choice(options)
    options = [
        f"{_cap(_lit_not(a, na))} or {_lit_not(b, nb)} causes {t}.",
        f"{t} occurs if and only if {_clause(a, na)} or {_clause(b, nb)}.",
        f"Either {_lit_absence(a, na)} or {_lit_absence(b, nb)} leads to {t}.",
        f"{t} occurs in every situation where {_clause(a, na)} or {_clause(b, nb)}, and in no other situation.",
    ]
    if not na and not nb:
        options.append(f"{t} occurs whenever at least one of {a} and {b} occurs, and otherwise does not.")
    return rng.choice(options)


def _join_names(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _units(scm: dict, rng: random.Random) -> list[tuple[str, object]]:
    """Group rules into sentence units: ('rule', idx) or ('group', (parent, [children]))."""
    rules = scm["rules"]
    by_parent: dict[int, list[int]] = {}
    for t in sorted(rules):
        op, inputs = rules[t]
        if op == "ID":
            by_parent.setdefault(inputs[0][0], []).append(t)
    grouped: dict[int, tuple[int, list[int]]] = {}
    for parent, kids in by_parent.items():
        if len(kids) >= 2 and rng.random() < 0.5 and len(rules) - len(grouped) - (len(kids) - 1) >= 3:
            grouped[kids[0]] = (parent, kids)
            for k in kids[1:]:
                grouped[k] = None  # type: ignore[assignment]
    units = []
    for t in sorted(rules):
        if t in grouped:
            if grouped[t] is not None:
                units.append(("group", grouped[t]))
        else:
            units.append(("rule", t))
    return units


def render(scm: dict, order: str, qtype: str, rng: random.Random) -> tuple[str, str]:
    n = scm["n"]
    names = _names(rng, n)
    rules = scm["rules"]
    units = _units(scm, rng)
    if order == "shuffled" and len(units) > 2:
        original = list(units)
        while units == original:
            rng.shuffle(units)
    style = "cb" if rng.random() < 0.2 else "mixed"
    if style == "cb":
        clauses = []
        for kind, payload in units:
            if kind == "group":
                parent, kids = payload
                clauses.append(f"{names[parent]} causes {_join_names([names[k] for k in kids])}")
            else:
                clauses.append(_cb_clause(rules[payload], names[payload], names, rng))
        body = "We know that " + (clauses[0] if len(clauses) == 1 else ", ".join(clauses[:-1]) + ", and " + clauses[-1]) + "."
    else:
        sents = []
        for kind, payload in units:
            if kind == "group":
                parent, kids = payload
                kid_names = _join_names([names[k] for k in kids])
                sents.append(rng.choice((f"{names[parent]} causes {kid_names}.", f"{names[parent]} leads to {kid_names}.")))
            else:
                sents.append(_mixed_sentence(rules[payload], names[payload], names, rng))
        body = " ".join(sents)
    obs_sents = []
    for o, v in sorted(scm["observations"].items()):
        nm = names[o]
        obs_sents.append(rng.choice((
            f"We observed {nm}." if v else f"We observed not {nm}.",
            f"{nm} was observed to occur." if v else f"{nm} was observed not to occur.",
        )))
    given_info = " ".join([rng.choice(PREAMBLES), body] + obs_sents)

    x, y = names[0], names[scm["target"]]
    extra = [(i, v) for i, v in scm["interventions"].items() if i != 0]
    if qtype in ("basic", "conditional"):
        question = rng.choice((
            f"Would {y} occur if not {x} instead of {x}?",
            f"Would {y} occur if {x} had not occurred?",
            f"Suppose {x} did not occur. Would {y} occur?",
        ))
    else:
        (vi, vv), = extra
        v = names[vi]
        if qtype == "joint":
            question = rng.choice((
                f"Would {y} occur if not {x} and {_lit_not(v, vv == 0)}?",
                f"Suppose {x} did not occur and, at the same time, {v} {'occurred' if vv else 'did not occur'}. Would {y} occur?",
            ))
        else:
            question = rng.choice((
                f"Assume not {x}, and based on this assumption, further suppose {_lit_not(v, vv == 0)}. Would {y} occur?",
                f"First assume {x} does not occur; then, under that assumption, further suppose {v} {'occurs' if vv else 'does not occur'}. Would {y} occur?",
            ))
    return given_info, question


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------


def _encode(scm: dict) -> dict:
    return {
        "n": scm["n"],
        "rules": [[t, op, [[i, bool(neg)] for i, neg in inputs]] for t, (op, inputs) in sorted(scm["rules"].items())],
        "interventions": [[i, v] for i, v in sorted(scm["interventions"].items())],
        "observations": [[i, v] for i, v in sorted(scm["observations"].items())],
        "target": scm["target"],
    }


def build(seed: int = TRAIN_SEED, per_cell_main: int = TRAIN_PER_CELL_MAIN,
          per_cell_large: int = TRAIN_PER_CELL_LARGE, id_prefix: str = "train") -> list[dict]:
    rng = random.Random(seed)
    items = []
    for size in MAIN_SIZES + LARGE_SIZES:
        per_cell = per_cell_main if size in MAIN_SIZES else per_cell_large
        for qtype in TYPES:
            for order in ORDERS:
                want = {0: per_cell // 2, 1: per_cell // 2}
                tries = 0
                while want[0] or want[1]:
                    tries += 1
                    if tries > 200000:
                        raise RuntimeError(f"could not fill cell {(size, qtype, order)}")
                    scm = sample_structure(rng, size, qtype)
                    ans = solve(scm["n"], scm["rules"], scm["interventions"], scm["observations"], scm["target"])
                    if ans is None or want[ans] == 0:
                        continue
                    if qtype == "conditional" and propagate(scm["n"], scm["rules"], scm["interventions"])[scm["target"]] is not None:
                        continue  # the observation must be needed to determine the answer
                    want[ans] -= 1
                    given_info, question = render(scm, order, qtype, rng)
                    items.append({
                        "given_info": given_info,
                        "question": question,
                        "answer": "yes" if ans == 1 else "no",
                        "type": qtype,
                        "size": size,
                        "order": order,
                        "scm": _encode(scm),
                    })
    rng.shuffle(items)
    for k, item in enumerate(items):
        digest = hashlib.sha256(f"{id_prefix}:{seed}:{k}:{item['question']}".encode()).hexdigest()[:10]
        item["question_id"] = f"{id_prefix}-{digest}"
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).with_name("train_set.json")))
    ap.add_argument("--seed", type=int, default=TRAIN_SEED)
    ap.add_argument("--per-cell-main", type=int, default=TRAIN_PER_CELL_MAIN)
    ap.add_argument("--per-cell-large", type=int, default=TRAIN_PER_CELL_LARGE)
    ap.add_argument("--id-prefix", default="train")
    a = ap.parse_args()
    items = build(a.seed, a.per_cell_main, a.per_cell_large, a.id_prefix)
    Path(a.out).write_text(json.dumps(items, indent=1) + "\n")
    print(f"wrote {len(items)} questions to {a.out}")


if __name__ == "__main__":
    main()
