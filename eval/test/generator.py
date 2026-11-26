"""Builder for the HIDDEN test slice (lives only in eval/test/).

Same SCM design as the public task description (four query families, 5-12
events, balanced answers, causal or shuffled rule order), but rendered with a
phrasing pool and a name inventory that appear nowhere outside this directory.
The frozen file `test_set.json` stores each question's text and its SCM; it
stores no answers. `eval/test/evaluate.py` derives the answers from the SCM in
memory, only after a method has returned its predictions.

Usage (rebuild the frozen file; the evaluator checks its SHA-256):
    python -m eval.test.generator --out eval/test/test_set.json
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

TEST_SEED = 7340211
TEST_PER_CELL_MAIN = 16
TEST_PER_CELL_LARGE = 8


# --- semantics --------------------------------------------------------------

def _kleene(op: str, inputs: list, values: dict) -> int | None:
    vals = []
    for idx, neg in inputs:
        v = values.get(idx)
        vals.append(None if v is None else (1 - v if neg else v))
    if op == "ID":
        return vals[0]
    if op == "NOT":
        return None if vals[0] is None else 1 - vals[0]
    if op == "AND":
        if 0 in vals:
            return 0
        return None if None in vals else 1
    if op == "OR":
        if 1 in vals:
            return 1
        return None if None in vals else 0
    raise ValueError(op)


def forward(n: int, rules: dict, fixed: dict) -> dict:
    values = dict(fixed)
    for i in range(n):
        if i in values:
            continue
        values[i] = _kleene(*rules[i], values) if i in rules else None
    return values


def exact_answer(n: int, rules: dict, interventions: dict, observations: dict, target: int) -> int | None:
    held = forward(n, rules, {**observations, **interventions})[target]
    if held is None:
        return None
    roots = [i for i in range(n) if i not in rules]
    free = [r for r in roots if r not in observations]
    seen = set()
    for bits in itertools.product((0, 1), repeat=len(free)):
        ctx = dict(zip(free, bits))
        ctx.update({r: v for r, v in observations.items() if r in roots})
        fact = forward(n, rules, ctx)
        if any(fact[o] != v for o, v in observations.items()):
            continue
        cf = {r: ctx[r] for r in roots}
        cf.update(interventions)
        seen.add(forward(n, rules, cf)[target])
    return held if seen == {held} else None


# --- structures -------------------------------------------------------------

def _pick(rng: random.Random, pairs) -> str:
    r, acc = rng.random(), 0.0
    for item, w in pairs:
        acc += w
        if r < acc:
            return item
    return pairs[-1][0]


def draw_structure(rng: random.Random, n: int, qtype: str) -> dict:
    rules: dict[int, tuple[str, list]] = {}
    roots = [0]
    observations: dict[int, int] = {}
    branch: list[int] = []
    join = None
    if qtype == "conditional":
        nonroot = rng.random() < 0.5
        k = rng.randint(1, n - 3 - (1 if nonroot else 0))
        roots.append(k)
        branch = [k]
        if nonroot:
            rules[k + 1] = (rng.choice(("ID", "NOT")), [(k, False)])
            branch.append(k + 1)
        observations[branch[-1]] = rng.randint(0, 1)
        join = branch[-1] + 1
    for i in range(1, n):
        if i in rules or i in roots:
            continue
        if i == join:
            ins = [(rng.choice(branch), rng.random() < NEGATE_INPUT_P),
                   (rng.randrange(0, branch[0]), rng.random() < NEGATE_INPUT_P)]
            rng.shuffle(ins)
            rules[i] = (rng.choice(("AND", "OR")), ins)
            continue
        op = _pick(rng, OP_WEIGHTS)
        if i < 2 and op in ("AND", "OR"):
            op = "ID"
        p1 = i - 1 if rng.random() < 0.6 else rng.randrange(0, i)
        if op in ("ID", "NOT"):
            rules[i] = (op, [(p1, False)])
        else:
            p2 = rng.choice([j for j in range(i) if j != p1])
            ins = [(p1, rng.random() < NEGATE_INPUT_P), (p2, rng.random() < NEGATE_INPUT_P)]
            rng.shuffle(ins)
            rules[i] = (op, ins)
    interventions = {0: 0}
    if qtype in ("joint", "nested"):
        v = rng.randint(1, n - 2)
        interventions[v] = 0 if rng.random() < 0.7 else 1
    return {"n": n, "rules": rules, "interventions": interventions,
            "observations": observations, "target": n - 1}


# --- names (test inventory) -------------------------------------------------

_HEADS = ["qu", "w", "h", "ch", "th", "y", "j", "c", "l", "r", "sh", "wr", "ph", "gw", "dw", "tw", "x"]
_NUCLEI = ["a", "e", "i", "o", "u", "au", "ei", "oo", "ai", "ea"]
_TAILS = ["", "", "l", "r", "th", "ve", "nn", "ck", "ss", "lt", "rn", "ff"]


def _fresh_names(rng: random.Random, n: int) -> list[str]:
    out: list[str] = []
    while len(out) < n:
        w = rng.choice(_HEADS) + rng.choice(_NUCLEI) + rng.choice(_HEADS) + rng.choice(_NUCLEI) + rng.choice(_TAILS)
        if len(w) < 5 or any(w.startswith(o.lower()) or o.lower().startswith(w) for o in out):
            continue
        out.append(w.capitalize())
    return out


# --- test phrasing pool -----------------------------------------------------

OPENINGS = (
    "Consider a closed hypothetical system governed only by the rules below; no unlisted factor "
    "plays any role, and each event happens precisely when its rule is satisfied.",
    "In an imaginary setting, the following rules are the only ones that matter, and an event "
    "takes place exactly when the condition stated for it is met.",
)


def _lack(name: str, neg: bool) -> str:
    return f"the lack of {name}" if neg else name


def _state(name: str, neg: bool) -> str:
    return f"{name} is absent" if neg else f"{name} happens"


def _up(s: str) -> str:
    return s[0].upper() + s[1:]


def _say_rule(rule: tuple, t: str, names: list[str], rng: random.Random) -> str:
    op, ins = rule
    if op == "ID":
        a = names[ins[0][0]]
        return rng.choice((
            f"{t} is triggered by {a}.",
            f"Whenever {a} happens, {t} happens too, and {t} never happens without {a}.",
            f"{a} gives rise to {t}.",
            f"{t} depends solely on {a}, happening precisely when {a} does.",
        ))
    if op == "NOT":
        a = names[ins[0][0]]
        return rng.choice((
            f"{a} inhibits {t}.",
            f"{t} happens only in the absence of {a}, and it does happen whenever {a} is absent.",
            f"{a} suppresses {t}.",
            f"If {a} fails to happen, {t} takes place; otherwise {t} does not.",
            f"{t} is triggered by the lack of {a}.",
        ))
    (ia, na), (ib, nb) = ins
    a, b = names[ia], names[ib]
    if op == "AND":
        opts = [
            f"{t} needs {_lack(a, na)} as well as {_lack(b, nb)}.",
            f"For {t} to happen, it is necessary and sufficient that {_state(a, na)} and {_state(b, nb)}.",
            f"{t} takes place when {_state(a, na)} and, at the same time, {_state(b, nb)}.",
        ]
        if not na and nb:
            opts.append(f"{a} triggers {t} unless {b} is present.")
        if na and nb:
            opts.append(f"{t} happens exactly when neither {a} nor {b} happens.")
        return rng.choice(opts)
    opts = [
        f"Any one of {_lack(a, na)} or {_lack(b, nb)} is enough to trigger {t}.",
        f"{t} happens as long as {_state(a, na)} or {_state(b, nb)}.",
        f"{t} takes place if {_state(a, na)}, and also if {_state(b, nb)}; in no other case.",
    ]
    if not na and not nb:
        opts.append(f"{t} fails to happen only if neither {a} nor {b} happens.")
    return rng.choice(opts)


def _listing(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _sentence_units(scm: dict, rng: random.Random) -> list:
    rules = scm["rules"]
    kids_of: dict[int, list[int]] = {}
    for t in sorted(rules):
        if rules[t][0] == "ID":
            kids_of.setdefault(rules[t][1][0][0], []).append(t)
    merged: dict[int, object] = {}
    for parent, kids in kids_of.items():
        if len(kids) >= 2 and rng.random() < 0.5 and len(rules) - len(merged) - (len(kids) - 1) >= 3:
            merged[kids[0]] = (parent, kids)
            for k in kids[1:]:
                merged[k] = None
    units = []
    for t in sorted(rules):
        if t not in merged:
            units.append(("one", t))
        elif merged[t] is not None:
            units.append(("many", merged[t]))
    return units


def phrase(scm: dict, order: str, qtype: str, rng: random.Random) -> tuple[str, str]:
    n = scm["n"]
    names = _fresh_names(rng, n)
    units = _sentence_units(scm, rng)
    if order == "shuffled" and len(units) > 2:
        first = list(units)
        while units == first:
            rng.shuffle(units)
    sents = []
    for kind, payload in units:
        if kind == "many":
            parent, kids = payload
            kid_names = [names[k] for k in kids]
            if len(kid_names) == 2:
                sents.append(rng.choice((
                    f"{names[parent]} gives rise to both {kid_names[0]} and {kid_names[1]}.",
                    f"{_listing(kid_names)} are each triggered by {names[parent]}.",
                )))
            else:
                sents.append(f"{_listing(kid_names)} are each triggered by {names[parent]}.")
        else:
            sents.append(_say_rule(scm["rules"][payload], names[payload], names, rng))
    for o, v in sorted(scm["observations"].items()):
        nm = names[o]
        sents.append(rng.choice((
            f"It has been confirmed that {nm} {'took' if v else 'did not take'} place.",
            f"{nm} is seen to be {'present' if v else 'absent'}.",
        )))
    given_info = " ".join([rng.choice(OPENINGS)] + sents)

    x, y = names[0], names[scm["target"]]
    if qtype in ("basic", "conditional"):
        question = rng.choice((
            f"Had {x} been absent, would {y} have happened?",
            f"Picture an alternative where {x} is switched off. Does {y} happen there?",
            f"Counterfactually, if {x} were prevented, would {y} take place?",
        ))
    else:
        (vi, vv), = [(i, v) for i, v in scm["interventions"].items() if i != 0]
        v = names[vi]
        if qtype == "joint":
            question = rng.choice((
                f"If {x} were blocked and, at the same time, {v} were {'forced to happen' if vv else 'blocked'}, would {y} happen?",
                f"Suppose we simultaneously prevent {x} and {'make ' + v + ' happen' if vv else 'prevent ' + v}. Does {y} take place?",
            ))
        else:
            question = rng.choice((
                f"Start from a world where {x} has been prevented. Within that world, additionally {'force ' + v + ' to happen' if vv else 'prevent ' + v}. Does {y} happen?",
                f"Take as given that {x} is absent; building on that assumption, also suppose that {v} {'happens' if vv else 'is absent'}. Would {y} take place?",
            ))
    return given_info, question


# --- builder ----------------------------------------------------------------

def _pack(scm: dict) -> dict:
    return {
        "n": scm["n"],
        "rules": [[t, op, [[i, bool(neg)] for i, neg in ins]] for t, (op, ins) in sorted(scm["rules"].items())],
        "interventions": [[i, v] for i, v in sorted(scm["interventions"].items())],
        "observations": [[i, v] for i, v in sorted(scm["observations"].items())],
        "target": scm["target"],
    }


def build_test(seed: int = TEST_SEED) -> list[dict]:
    rng = random.Random(seed)
    items = []
    for size in MAIN_SIZES + LARGE_SIZES:
        per_cell = TEST_PER_CELL_MAIN if size in MAIN_SIZES else TEST_PER_CELL_LARGE
        for qtype in TYPES:
            for order in ORDERS:
                need = {0: per_cell // 2, 1: per_cell // 2}
                guard = 0
                while need[0] or need[1]:
                    guard += 1
                    if guard > 200000:
                        raise RuntimeError(f"cannot fill {(size, qtype, order)}")
                    scm = draw_structure(rng, size, qtype)
                    ans = exact_answer(scm["n"], scm["rules"], scm["interventions"], scm["observations"], scm["target"])
                    if ans is None or need[ans] == 0:
                        continue
                    if qtype == "conditional" and forward(scm["n"], scm["rules"], scm["interventions"])[scm["target"]] is not None:
                        continue  # the observation must be needed to determine the answer
                    need[ans] -= 1
                    given_info, question = phrase(scm, order, qtype, rng)
                    items.append({"given_info": given_info, "question": question, "type": qtype,
                                  "size": size, "order": order, "scm": _pack(scm)})
    rng.shuffle(items)
    for k, item in enumerate(items):
        item["question_id"] = "q" + hashlib.sha256(f"{seed}:{k}:{item['given_info']}".encode()).hexdigest()[:12]
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).with_name("test_set.json")))
    a = ap.parse_args()
    items = build_test()
    Path(a.out).write_text(json.dumps(items, indent=1) + "\n")
    print(f"wrote {len(items)} questions to {a.out}")


if __name__ == "__main__":
    main()
