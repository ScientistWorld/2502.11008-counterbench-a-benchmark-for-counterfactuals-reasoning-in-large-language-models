"""Weaker variant: the reference CoIn executor with its key idea removed.

CoIn's contribution is iterative search over intermediate variables with
backtracking to unresolved dependencies. Here that loop is removed: rules are
visited exactly once, in the order they appear in the text, and the answer is
read off whatever was resolved (unresolved target -> "no"). Same extraction
and value collection as the reference (method/ and data/ code reused).

With --reverse the single pass visits rules in reverse textual order, i.e. the
search is removed AND the method cannot rely on the text being listed in
causal order.
"""

from __future__ import annotations

import argparse
import sys

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import load_alpha, parse_assignments, parse_rules, target_variable  # noqa: E402
from method.coin_search import infer_rule  # noqa: E402


def solve(item: dict, reverse: bool) -> str:
    rules = parse_rules(item["given_info"])
    vals = dict(parse_assignments(item))
    for r in (list(reversed(rules)) if reverse else rules):
        if r.target in vals:
            continue
        v = infer_rule(r, vals)
        if v is not None:
            vals[r.target] = v
    return "yes" if vals.get(target_variable(item["question"])) == 1 else "no"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reverse", action="store_true")
    a = ap.parse_args()
    write_predictions({x["question_id"]: solve(x, a.reverse) for x in load_alpha()})
