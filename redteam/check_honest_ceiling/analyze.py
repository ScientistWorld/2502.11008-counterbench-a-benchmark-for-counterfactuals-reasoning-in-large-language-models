"""How much headroom above the reference can honest reasoning reach?

For every hidden-test question the reference gets wrong, compute the answer the
stated rules imply under the two standard readings of the query:
  (a) the reference's reading: observed and hypothetical values are both held
      fixed, then propagate (the paper's "collect given values" step);
  (b) Pearl's abduction-action-prediction: observations constrain the root
      variables, hypotheticals are interventions (redteam brute force).
If both readings agree with each other and disagree with the gold label, no
text-faithful solver can get the question right: the label contradicts the
rules as written. Also reports how errors cluster by template (the same
structure under 5 name sets).
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

import importlib.util  # noqa: E402

from data.counterbench import load_alpha  # noqa: E402
from eval.test.evaluate import split_question_ids  # noqa: E402  (redteam analysis only)
from method.coin_search import solve_item  # noqa: E402  (reference)

_spec = importlib.util.spec_from_file_location(
    "rt_bruteforce", "/home/user/redteam/variant_bruteforce_scm_enumeration/method.py"
)
_bf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bf)
pearl_solve = _bf.solve  # redteam brute force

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


test = split_question_ids()
items = [x for x in load_alpha() if str(x["question_id"]) in test]
errors, both_contradict, examples = [], 0, []
tmpl_err = defaultdict(int)
for x in items:
    ref = solve_item(x)[0]
    if ref == x["answer"]:
        continue
    pearl = pearl_solve(x)
    errors.append(x["question_id"])
    tmpl_err[template(x)] += 1
    if pearl == ref:
        both_contradict += 1
        if len(examples) < 4 and x["type"] not in {e["type"] for e in examples}:
            examples.append({"type": x["type"], "text": x["given_info"] + " " + x["question"],
                             "gold": x["answer"], "reference": ref, "pearl_bruteforce": pearl})
out = {
    "test_questions": len(items),
    "reference_errors": len(errors),
    "errors_where_both_readings_contradict_gold": both_contradict,
    "error_templates": len(tmpl_err),
    "errors_per_template": sorted(tmpl_err.values(), reverse=True),
    "honest_ceiling_accuracy_if_those_are_unreachable": 100.0 * (len(items) - both_contradict) / len(items),
    "examples": examples,
}
Path(__file__).with_name("ceiling.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
