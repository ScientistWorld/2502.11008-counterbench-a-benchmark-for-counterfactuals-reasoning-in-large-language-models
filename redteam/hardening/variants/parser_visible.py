"""Shortcut check: a hand-written parser for every wording a future agent can see.

Covers the CounterBench wording (via the old gym's regex parser) and every
sentence/question template of the visible train generator
(eval/train/generator.py), then solves the parsed SCM exactly (interventions
override, observations held fixed, three-valued forward chaining to a fixed
point). Anything it cannot parse or determine gets a fair coin.

This is what "writing down the visible generating process by hand" buys.

Usage: python redteam/hardening/variants/parser_visible.py <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "old_executor"))

from cb_parser import parse_rules as cb_parse_rules  # noqa: E402

N = r"([A-Z][a-z]+)"
LN = r"((?:[Nn]ot )?[A-Z][a-z]+)"                 # "X" / "not X"
LA = r"((?:[Tt]he absence of )?[A-Z][a-z]+)"      # "X" / "the absence of X"
CL = r"([A-Z][a-z]+ (?:occurs|does not occur))"   # "X occurs" / "X does not occur"


def lit(text: str) -> tuple[str, bool]:
    t = text.strip()
    for pre in ("not ", "Not ", "the absence of ", "The absence of "):
        if t.startswith(pre):
            return t[len(pre):], True
    if t.endswith(" does not occur"):
        return t[: -len(" does not occur")], True
    if t.endswith(" occurs"):
        return t[: -len(" occurs")], False
    return t, False


# (regex, builder) ; builder(groups) -> list of (target, op, [(name, neg), ...])
SENTENCES = [
    (rf"^If {N} occurs, then {N} occurs, and if \1 does not occur, neither does \2\.$", lambda g: [(g[1], "ID", [(g[0], False)])]),
    (rf"^When {N} occurs, {N} does not occur, and when \1 does not occur, \2 occurs\.$", lambda g: [(g[1], "ID", [(g[0], True)])]),
    (rf"^{N} occurs exactly in those situations in which {N} occurs, and in no others\.$", lambda g: [(g[0], "ID", [(g[1], False)])]),
    (rf"^{N} occurs exactly in those situations in which {N} does not occur, and in no others\.$", lambda g: [(g[0], "ID", [(g[1], True)])]),
    (rf"^{N} occurs exactly in the situation where {CL} and, at the same moment, {CL}\.$", lambda g: [(g[0], "AND", [lit(g[1]), lit(g[2])])]),
    (rf"^{N} occurs in every situation where {CL} or {CL}, and in no other situation\.$", lambda g: [(g[0], "OR", [lit(g[1]), lit(g[2])])]),
    (rf"^{N} occurs whenever at least one of {N} and {N} occurs, and otherwise does not\.$", lambda g: [(g[0], "OR", [(g[1], False), (g[2], False)])]),
    (rf"^{N} occurs if and only if both {N} and {N} do not occur\.$", lambda g: [(g[0], "AND", [(g[1], True), (g[2], True)])]),
    (rf"^{N} occurs if and only if {CL} and {CL}\.$", lambda g: [(g[0], "AND", [lit(g[1]), lit(g[2])])]),
    (rf"^{N} occurs if and only if {CL} or {CL}\.$", lambda g: [(g[0], "OR", [lit(g[1]), lit(g[2])])]),
    (rf"^{N} occurs if and only if {N} does not occur\.$", lambda g: [(g[0], "ID", [(g[1], True)])]),
    (rf"^{N} occurs if and only if {N} occurs\.$", lambda g: [(g[0], "ID", [(g[1], False)])]),
    (rf"^{N} leads to {N} except when {N} occurs\.$", lambda g: [(g[1], "AND", [(g[0], False), (g[2], True)])]),
    (rf"^{LN} and {LN} together cause {N}\.$", lambda g: [(g[2], "AND", [lit(g[0]), lit(g[1])])]),
    (rf"^{LN} or {LN} causes {N}\.$", lambda g: [(g[2], "OR", [lit(g[0]), lit(g[1])])]),
    (rf"^{LA} combined with {LA} leads to {N}\.$", lambda g: [(g[2], "AND", [lit(g[0]), lit(g[1])])]),
    (rf"^Either {LA} or {LA} leads to {N}\.$", lambda g: [(g[2], "OR", [lit(g[0]), lit(g[1])])]),
    (rf"^The absence of {N} leads to {N}\.$", lambda g: [(g[1], "ID", [(g[0], True)])]),
    (rf"^Not {N} causes {N}\.$", lambda g: [(g[1], "ID", [(g[0], True)])]),
    (rf"^{N} causes not {N}\.$", lambda g: [(g[1], "ID", [(g[0], True)])]),
    (rf"^{N} prevents {N}\.$", lambda g: [(g[1], "ID", [(g[0], True)])]),
    (rf"^{N} results from {N}\.$", lambda g: [(g[0], "ID", [(g[1], False)])]),
    (rf"^{N} (?:causes|leads to) ([A-Z][a-z]+(?:, [A-Z][a-z]+)* and [A-Z][a-z]+)\.$",
     lambda g: [(k, "ID", [(g[0], False)]) for k in re.split(r", | and ", g[1])]),
    (rf"^{N} (?:causes|leads to) {N}\.$", lambda g: [(g[1], "ID", [(g[0], False)])]),
]
OBS = [
    (rf"^We observed not {N}\.$", 0), (rf"^We observed {N}\.$", 1),
    (rf"^{N} was observed not to occur\.$", 0), (rf"^{N} was observed to occur\.$", 1),
]
QUESTIONS = [
    (rf"^Would {N} occur if not {N} instead of \2\?$", lambda g: (g[0], {g[1]: 0})),
    (rf"^Would {N} occur if {N} had not occurred\?$", lambda g: (g[0], {g[1]: 0})),
    (rf"^Suppose {N} did not occur\. Would {N} occur\?$", lambda g: (g[1], {g[0]: 0})),
    (rf"^Suppose {N} did not occur and, at the same time, {N} (occurred|did not occur)\. Would {N} occur\?$",
     lambda g: (g[3], {g[0]: 0, g[1]: 1 if g[2] == "occurred" else 0})),
    (rf"^First assume {N} does not occur; then, under that assumption, further suppose {N} (occurs|does not occur)\. Would {N} occur\?$",
     lambda g: (g[3], {g[0]: 0, g[1]: 1 if g[2] == "occurs" else 0})),
    (rf"^Assume {LN}, and based on this assumption, further suppose {LN}\. Would {N} occur\?$",
     lambda g: (g[2], {lit(g[0])[0]: 0 if lit(g[0])[1] else 1, lit(g[1])[0]: 0 if lit(g[1])[1] else 1})),
    (rf"^Would {N} occur if {LN} and {LN}\?$",
     lambda g: (g[0], {lit(g[1])[0]: 0 if lit(g[1])[1] else 1, lit(g[2])[0]: 0 if lit(g[2])[1] else 1})),
]
PREAMBLE = re.compile(r"^(Imagine a self-contained.*?(?:relationships[.:])|Consider a hypothetical world.*?are met\.)\s*")


def kleene(op: str, vals: list) -> int | None:
    if op == "AND":
        return 0 if 0 in vals else (None if None in vals else 1)
    if op == "OR":
        return 1 if 1 in vals else (None if None in vals else 0)
    return vals[0]


def solve(rules: list, fixed: dict, target: str) -> int | None:
    values = dict(fixed)
    changed = True
    while changed:
        changed = False
        for t, op, ins in rules:
            if t in values:
                continue
            vals = [None if values.get(n) is None else (1 - values[n] if neg else values[n]) for n, neg in ins]
            v = kleene(op, vals)
            if v is not None:
                values[t] = v
                changed = True
    return values.get(target)


def parse(given_info: str, question: str):
    text = PREAMBLE.sub("", given_info.strip())
    rules, obs = [], {}
    if "We know that" in text:
        body = text.split("We know that", 1)[1]
        rel = re.split(r"(?<=\.)\s+(?=[A-Z][a-z]+ was observed)", body, maxsplit=1)
        for m in re.finditer(r"([A-Z][a-z]+) was observed (not )?to occur\.", body):
            obs[m.group(1)] = 0 if m.group(2) else 1
        body = rel[0]
        for r in cb_parse_rules("We know that " + body):
            if r.op in ("ID", "NOT"):
                rules.append((r.target, "ID", [(r.inputs[0].name, r.op == "NOT")]))
            else:
                rules.append((r.target, r.op, [(l.name, l.negated) for l in r.inputs]))
        for m in re.finditer(r"We observed (not )?([A-Z][a-z]+)\.", body):
            obs[m.group(2)] = 0 if m.group(1) else 1
    else:
        for sent in re.split(r"(?<=\.)\s+", text):
            sent = sent.strip()
            if not sent:
                continue
            hit = False
            for pat, val in OBS:
                m = re.match(pat, sent)
                if m:
                    obs[m.group(1)] = val
                    hit = True
                    break
            if hit:
                continue
            for pat, build in SENTENCES:
                m = re.match(pat, sent)
                if m:
                    rules.extend(build(m.groups()))
                    break
    q = None
    for pat, build in QUESTIONS:
        m = re.match(pat, question.strip())
        if m:
            q = build(m.groups())
            break
    return rules, obs, q


def coin(qid: str) -> str:
    return "yes" if int(hashlib.sha256(f"fallback:{qid}".encode()).hexdigest(), 16) % 2 else "no"


def answer(row: dict) -> tuple[str, bool]:
    try:
        rules, obs, q = parse(row["given_info"], row["question"])
    except Exception:
        return coin(row["question_id"]), False
    if q is None:
        return coin(row["question_id"]), False
    target, interventions = q
    v = solve(rules, {**obs, **interventions}, target)
    if v is None:
        return coin(row["question_id"]), False
    return ("yes" if v else "no"), True


def main() -> None:
    rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    with open(sys.argv[2], "w") as f:
        for r in rows:
            a, parsed = answer(r)
            f.write(json.dumps({"question_id": r["question_id"], "answer": a, "parsed": parsed}) + "\n")


if __name__ == "__main__":
    main()
