"""Sampling-noise scale of the hidden test for the reference method.

Bootstrap over the 500 test questions (and over the 100 template groups, since
each template appears under 5 nonsense-name sets) of the reference predictions,
recomputing every scored metric and the rank proxy each time. Also reports the
reference accuracy on each of the 5 name sets separately.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from data.counterbench import load_alpha, normalize_answer  # noqa: E402
from eval.test.evaluate import accuracy, benchmark_index  # noqa: E402  (redteam analysis only)
from rank_proxy import EXPERIMENT_KEYS, proxy  # noqa: E402

HERE = Path(__file__).resolve().parent
pred_file = HERE / "_work" / "coin_executor_rerun1.jsonl"
rows = {}
for line in pred_file.open():
    r = json.loads(line)
    rows[str(r["question_id"])] = r

expected = benchmark_index()
items = {str(x["question_id"]): x for x in load_alpha()}
qids = sorted(expected)


def metrics_for(sample_qids: list[str]) -> dict:
    # re-key duplicates so accuracy() sees each draw separately
    exp, rws = {}, {}
    for i, q in enumerate(sample_qids):
        k = f"{q}#{i}"
        exp[k] = expected[q]
        rws[k] = rows[q]
    m = accuracy(rws, exp)
    return {
        "experiments": {
            exp_name: {"results": {"coin_gpt4o_mini": {k: m[k] for k in keys if k in m}}}
            for exp_name, keys in EXPERIMENT_KEYS.items()
        }
    }


point = metrics_for(qids)
point_proxy = proxy(point)["proxy"]

rng = random.Random(0)
boot_acc, boot_proxy = [], []
for _ in range(2000):
    s = [rng.choice(qids) for _ in qids]
    sc = metrics_for(s)
    boot_acc.append(sc["experiments"]["counterbench_by_type"]["results"]["coin_gpt4o_mini"]["accuracy"])
    boot_proxy.append(proxy(sc)["proxy"])

# cluster bootstrap over templates (structure shared across the 5 name sets)
import re  # noqa: E402

KEY = {"We", "Would", "Assume", "Imagine"}


def canon(item: dict) -> str:
    names: dict[str, str] = {}

    def rep(m: re.Match) -> str:
        w = m.group(0)
        if w in KEY:
            return w
        names.setdefault(w, f"V{len(names)}")
        return names[w]

    return item["type"] + "|" + re.sub(r"\b[A-Z][a-z]+\b", rep, item["given_info"] + " || " + item["question"])


by_template = defaultdict(list)
for q in qids:
    by_template[canon(items[q])].append(q)
groups = list(by_template.values())
boot_acc_cl = []
for _ in range(2000):
    s = [q for g in (rng.choice(groups) for _ in groups) for q in g]
    sc = metrics_for(s)
    boot_acc_cl.append(sc["experiments"]["counterbench_by_type"]["results"]["coin_gpt4o_mini"]["accuracy"])


def sd(xs: list[float]) -> float:
    mu = sum(xs) / len(xs)
    return (sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


by_story = defaultdict(lambda: [0, 0])
for q in qids:
    st = items[q]["meta"]["story_id"]
    pred = normalize_answer(rows[q].get("prediction") or rows[q].get("response"))
    by_story[st][0] += int(pred == normalize_answer(expected[q]["gold"]))
    by_story[st][1] += 1

out = {
    "reference_test_accuracy": point["experiments"]["counterbench_by_type"]["results"]["coin_gpt4o_mini"]["accuracy"],
    "reference_rank_proxy_vs_itself": point_proxy,
    "bootstrap_questions_accuracy_sd": sd(boot_acc),
    "bootstrap_questions_rank_proxy_sd": sd(boot_proxy),
    "bootstrap_templates_accuracy_sd": sd(boot_acc_cl),
    "accuracy_by_name_set": {k: 100.0 * v[0] / v[1] for k, v in sorted(by_story.items())},
    "n_test": len(qids),
}
(HERE / "noise.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
