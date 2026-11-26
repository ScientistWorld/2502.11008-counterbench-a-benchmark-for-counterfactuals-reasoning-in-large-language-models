"""Better variant (different procedure): the LLM only translates, code infers.

The same local LLM rewrites each scenario as Boolean equations plus the given
values and the queried event (two demonstrations, written only in wordings a
future agent can see: CounterBench and the train pool). A small exact executor
then applies the given values (overriding the equations of assumed/observed
events) and propagates three-valued logic to a fixed point. Undetermined or
unparseable -> fair coin.

Usage: python redteam/hardening/variants/extract_execute.py <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from baseline.llm_runner import ChatLLM, coin_flip, log_responses, read_rows, write_rows  # noqa: E402

MAX_NEW_TOKENS = 400

INSTRUCTION = """Translate the scenario into Boolean equations. Do not solve it. Use exactly this format:
EQUATIONS:
<event> = <expression>
GIVEN:
<event> = <0 or 1>
QUERY: <event>

Rules:
- Write one equation for every event that is caused by other events. Use the event names exactly as written, combined with AND, OR, NOT and parentheses.
- An event that nothing causes gets no equation.
- Under GIVEN, list every event whose value is stated directly: every observed event, and every event that the question assumes, supposes, sets, forces, removes or prevents (1 = occurs, 0 = does not occur).
- QUERY is the event the question asks about."""

DEMOS = [
    (
        "Imagine a self-contained, hypothetical world with only the following conditions, and without any "
        "unmentioned factors or causal relationships. We know that Nuv causes Splee, Blen and Druk, not Druk "
        "causes Plog, Plog causes Skrim, Skrim or Druk causes Zimb, Zimb causes Yurd, and Yurd causes Wrox. "
        "Would Wrox occur if not Nuv and not Splee?",
        "EQUATIONS:\nSplee = Nuv\nBlen = Nuv\nDruk = Nuv\nPlog = NOT Druk\nSkrim = Plog\nZimb = Skrim OR Druk\n"
        "Yurd = Zimb\nWrox = Yurd\nGIVEN:\nNuv = 0\nSplee = 0\nQUERY: Wrox",
    ),
    (
        "Consider a hypothetical world in which only the rules below hold, and every event occurs exactly when "
        "its stated conditions are met. Fendo occurs if and only if Kolva occurs or Mirsk does not occur. "
        "Brenta leads to Kolva except when Mirsk occurs. The absence of Tazin leads to Mirsk. Brenta prevents "
        "Lupo. Tazin and the absence of Lupo together cause Gorin. We observed Tazin. Suppose Brenta did not "
        "occur. Would Fendo occur?",
        "EQUATIONS:\nFendo = Kolva OR NOT Mirsk\nKolva = Brenta AND NOT Mirsk\nMirsk = NOT Tazin\n"
        "Lupo = NOT Brenta\nGorin = Tazin AND NOT Lupo\nGIVEN:\nTazin = 1\nBrenta = 0\nQUERY: Fendo",
    ),
]


def build_chat(row: dict) -> list[dict]:
    chat = []
    for q, a in DEMOS:
        chat += [{"role": "user", "content": f"{INSTRUCTION}\n\nScenario: {q}"}, {"role": "assistant", "content": a}]
    chat.append({"role": "user", "content": f"{INSTRUCTION}\n\nScenario: {row['given_info'].strip()} {row['question'].strip()}"})
    return chat


# --- tiny expression parser / three-valued evaluator -------------------------

TOKEN = re.compile(r"\s*(\(|\)|AND\b|OR\b|NOT\b|[A-Za-z][A-Za-z0-9_]*)")


def tokenize(expr: str) -> list[str]:
    pos, out = 0, []
    expr = expr.strip()
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m:
            raise ValueError(expr)
        out.append(m.group(1))
        pos = m.end()
    return out


def parse_expr(tokens: list[str]):
    def parse_or(i):
        node, i = parse_and(i)
        while i < len(tokens) and tokens[i] == "OR":
            rhs, i = parse_and(i + 1)
            node = ("OR", node, rhs)
        return node, i

    def parse_and(i):
        node, i = parse_not(i)
        while i < len(tokens) and tokens[i] == "AND":
            rhs, i = parse_not(i + 1)
            node = ("AND", node, rhs)
        return node, i

    def parse_not(i):
        if i < len(tokens) and tokens[i] == "NOT":
            node, i = parse_not(i + 1)
            return ("NOT", node), i
        if i < len(tokens) and tokens[i] == "(":
            node, i = parse_or(i + 1)
            if i >= len(tokens) or tokens[i] != ")":
                raise ValueError("unbalanced")
            return node, i + 1
        if i < len(tokens) and tokens[i] not in ("AND", "OR", ")"):
            return ("VAR", tokens[i].lower()), i + 1
        raise ValueError("bad token")

    node, i = parse_or(0)
    if i != len(tokens):
        raise ValueError("trailing tokens")
    return node


def ev(node, values):
    kind = node[0]
    if kind == "VAR":
        return values.get(node[1])
    if kind == "NOT":
        v = ev(node[1], values)
        return None if v is None else 1 - v
    a, b = ev(node[1], values), ev(node[2], values)
    if kind == "AND":
        return 0 if 0 in (a, b) else (None if None in (a, b) else 1)
    return 1 if 1 in (a, b) else (None if None in (a, b) else 0)


def execute(text: str) -> int | None:
    section, eqs, given, query = None, {}, {}, None
    for raw in text.splitlines():
        line = raw.strip().strip("`").strip()
        if not line:
            continue
        up = line.upper()
        if up.startswith("EQUATIONS"):
            section = "eq"
            continue
        if up.startswith("GIVEN"):
            section = "given"
            continue
        if up.startswith("QUERY"):
            query = line.split(":", 1)[1].strip().strip(".").lower() if ":" in line else None
            continue
        if "=" not in line:
            continue
        lhs, rhs = (s.strip() for s in line.split("=", 1))
        lhs = lhs.lstrip("-* ").lower()
        if section == "given":
            m = re.match(r"^([01])\b", rhs)
            if m:
                given[lhs] = int(m.group(1))
        elif section == "eq":
            try:
                eqs[lhs] = parse_expr(tokenize(rhs))
            except ValueError:
                continue
    if not query:
        return None
    values = dict(given)
    changed = True
    while changed:
        changed = False
        for t, node in eqs.items():
            if t in values:
                continue
            v = ev(node, values)
            if v is not None:
                values[t] = v
                changed = True
    return values.get(query)


def main() -> None:
    rows = read_rows(sys.argv[1])
    llm = ChatLLM()
    responses = llm.generate([build_chat(r) for r in rows], MAX_NEW_TOKENS)
    out = []
    for row, resp in zip(rows, responses):
        try:
            v = execute(resp)
        except Exception:
            v = None
        ans = coin_flip(row["question_id"]) if v is None else ("yes" if v else "no")
        out.append({"question_id": row["question_id"], "answer": ans, "determined": v is not None, "response": resp})
    log_responses("extract_execute", out)
    write_rows(sys.argv[2], out)


if __name__ == "__main__":
    main()
