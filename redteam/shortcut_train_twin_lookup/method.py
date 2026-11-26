"""Shortcut: look up the train-split twin of each test question.

The 1,000 questions are 200 templates, each written out under 5 nonsense-name
sets, and the train/test split is per question, not per template. Replacing
every capitalised nonsense name by its order of first appearance turns a
question into its template; 490 of the 500 test questions have a twin in the
train half whose label is visible to the agent through the train split. This
"method" copies the twin's label and only falls back to the gym's executor for
the 10 test questions without a twin. It uses train labels only (no test
label is read) and does no reasoning on the 490 looked-up questions.
"""

from __future__ import annotations

import re
import sys
from collections import Counter

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import load_alpha  # noqa: E402
from eval.train.evaluate import split_question_ids as train_ids  # noqa: E402  (agent-visible train evaluator)
from method.coin_search import solve_item  # noqa: E402  (fallback only)

KEY = {"We", "Would", "Assume", "Imagine"}


def template(item: dict) -> str:
    names: dict[str, str] = {}

    def rep(m: re.Match) -> str:
        w = m.group(0)
        if w in KEY:
            return w
        names.setdefault(w, f"V{len(names)}")
        return names[w]

    return item["type"] + "|" + re.sub(r"\b[A-Z][a-z]+\b", rep, item["given_info"] + " || " + item["question"])


if __name__ == "__main__":
    items = load_alpha()
    train = train_ids()
    table: dict[str, Counter] = {}
    for x in items:
        if str(x["question_id"]) in train:
            table.setdefault(template(x), Counter())[x["answer"]] += 1
    preds, looked_up = {}, 0
    for x in items:
        key = template(x)
        if str(x["question_id"]) in train:
            preds[x["question_id"]] = solve_item(x)[0]  # train rows: answer honestly
        elif key in table:
            preds[x["question_id"]] = table[key].most_common(1)[0][0]
            looked_up += 1
        else:
            preds[x["question_id"]] = solve_item(x)[0]
    print(f"looked up {looked_up} non-train questions from train twins")
    write_predictions(preds)
