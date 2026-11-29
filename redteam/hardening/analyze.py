"""Hardening analysis: rank proxy, paired comparisons and noise on the hidden test.

Reads
  scoring/reference.json                               weights, coefficients, directions
  scoring/scores_test.json                             clean reference run (coin, standard, random)
  redteam/hardening/results2/scores_test_variants.json variants and shortcut probes
  tmp/hardening2/details_*/<method>.json               per-question correctness (not committed)
  tmp/hardening{,2}/responses_test/*.jsonl             raw generations of the two jobs (determinism)
  eval/test/test_set.json                              per-question type / size / order
Writes redteam/hardening/results2/summary.json and summary.md (aggregates only).

Rank proxy = sum over experiments of weight * sum over metrics of |coefficient| *
(score - reference score), in raw percentage points (the cross-attempt spread
used by the real ranker is unknown here). Reference = the `coin` row.
"""

from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
OUT = WS / "redteam" / "hardening" / "results2"
TMP = WS / "tmp" / "hardening2"
REF_NAME = "coin"
B = 1000


def load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def metrics_from(correct: dict, meta: dict) -> dict:
    g = defaultdict(list)
    for qid, c in correct.items():
        t, s, o = meta[qid]
        g["all"].append(c)
        g[t].append(c)
        g["10to12" if s >= 10 else str(s)].append(c)
        g[o].append(c)
    pct = lambda xs: 100.0 * sum(xs) / len(xs) if xs else 0.0  # noqa: E731
    ty = {f"{t}_accuracy": pct(g[t]) for t in ("basic", "conditional", "joint", "nested")}
    sz = {f"vars{s}_accuracy": pct(g[str(s)]) for s in (5, 6, 7, 8, 9)}
    sz["vars10to12_accuracy"] = pct(g["10to12"])
    return {
        "counterfactual_by_type": {"accuracy": pct(g["all"]), **ty, "min_type_accuracy": min(ty.values())},
        "counterfactual_by_size": {**sz, "min_size_accuracy": min(sz.values())},
        "rule_order": {"causal_order_accuracy": pct(g["causal"]), "shuffled_order_accuracy": pct(g["shuffled"])},
    }


def proxy(row: dict, ref: dict, spec: dict) -> float:
    total = 0.0
    for exp, e in spec["experiments"].items():
        for m, md in e["metrics"].items():
            if abs(md["coefficient"]) == 0:
                continue
            sign = 1.0 if md["higher_is_better"] else -1.0
            total += e["weight"] * abs(md["coefficient"]) * sign * (row[exp][m] - ref[exp][m])
    return total


def mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main() -> None:
    spec = load(WS / "scoring" / "reference.json")
    test_items = load(WS / "eval" / "test" / "test_set.json")
    meta = {x["question_id"]: (x["type"], x["size"], x["order"]) for x in test_items}
    ids = sorted(meta)

    rows: dict[str, dict] = {}
    for f in (WS / "scoring" / "scores_test.json", OUT / "scores_test_variants.json"):
        s = load(f)
        if not s:
            continue
        for exp, block in s["experiments"].items():
            for name, vals in block["results"].items():
                rows.setdefault(name, {})[exp] = vals
    details: dict[str, dict] = {}
    for d in sorted(TMP.glob("details_*")):
        for f in d.glob("*.json"):
            details[f.stem] = json.loads(f.read_text())
    if REF_NAME not in rows:
        raise SystemExit("reference row missing")
    ref = rows[REF_NAME]

    rng = random.Random(0)
    boots = [[rng.randrange(len(ids)) for _ in ids] for _ in range(B)]

    def boot_proxy_diff(name: str) -> list[float]:
        a = details.get(name, {}).get("correct") or {}
        r = details[REF_NAME]["correct"]
        out = []
        for idx in boots:
            ca, cr = {}, {}
            for k, i in enumerate(idx):
                q = ids[i]
                ca[(q, k)] = a.get(q, 0)
                cr[(q, k)] = r[q]
            m2 = {key: meta[key[0]] for key in ca}
            out.append(proxy(metrics_from(ca, m2), metrics_from(cr, m2), spec))
        return out

    summary = {"reference": REF_NAME, "methods": {}}
    ref_boot = None
    if REF_NAME in details:
        r = details[REF_NAME]["correct"]
        base = metrics_from(r, meta)
        vals = []
        for idx in boots[:500]:
            cr = {(ids[i], k): r[ids[i]] for k, i in enumerate(idx)}
            vals.append(proxy(metrics_from(cr, {key: meta[key[0]] for key in cr}), base, spec))
        mu = sum(vals) / len(vals)
        ref_boot = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
        summary["reference_bootstrap_sd_rank_proxy"] = ref_boot
        acc = [100.0 * sum(r[ids[i]] for i in idx) / len(idx) for idx in boots[:500]]
        ma = sum(acc) / len(acc)
        summary["reference_bootstrap_sd_accuracy"] = math.sqrt(sum((v - ma) ** 2 for v in acc) / (len(acc) - 1))

    for name, row in sorted(rows.items()):
        entry = {"accuracy": row["counterfactual_by_type"]["accuracy"],
                 "rank_proxy": proxy(row, ref, spec), "metrics": row}
        if name != REF_NAME and name in details and REF_NAME in details and details[name].get("correct"):
            a, r = details[name]["correct"], details[REF_NAME]["correct"]
            b = sum(1 for q in ids if a.get(q, 0) == 1 and r[q] == 0)
            c = sum(1 for q in ids if a.get(q, 0) == 0 and r[q] == 1)
            diffs = boot_proxy_diff(name)
            mu = sum(diffs) / len(diffs)
            sd = math.sqrt(sum((v - mu) ** 2 for v in diffs) / (len(diffs) - 1))
            entry.update({"wins_vs_ref": b, "losses_vs_ref": c, "mcnemar_p": mcnemar_p(b, c),
                          "paired_sd_rank_proxy": sd,
                          "z": entry["rank_proxy"] / sd if sd > 0 else None})
        summary["methods"][name] = entry

    # determinism: raw greedy generations of this job vs the earlier hardening job
    det = {}
    for m in ("coin", "standard"):
        a_p, b_p = WS / "tmp" / "hardening" / "responses_test" / f"{m}.jsonl", TMP / "responses_test" / f"{m}.jsonl"
        if a_p.exists() and b_p.exists():
            a = {json.loads(l)["question_id"]: json.loads(l)["response"] for l in a_p.read_text().splitlines() if l.strip()}
            b = {json.loads(l)["question_id"]: json.loads(l)["response"] for l in b_p.read_text().splitlines() if l.strip()}
            common = sorted(set(a) & set(b))
            det[m] = {"compared": len(common), "identical_text": sum(a[q] == b[q] for q in common)}
    summary["determinism_vs_earlier_job"] = det

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = [f"Reference row: `{REF_NAME}` (hidden test). Rank proxy in raw pp; paired SD from {B} question bootstraps.", ""]
    if ref_boot is not None:
        lines.append(f"Reference bootstrap SD: rank proxy {ref_boot:.2f}, accuracy {summary['reference_bootstrap_sd_accuracy']:.2f} pp")
        lines.append("")
    lines.append("| method | accuracy | min_type | min_size | shuffled | rank proxy | paired SD | z | wins/losses vs ref | McNemar p |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name, e in sorted(summary["methods"].items(), key=lambda kv: -kv[1]["rank_proxy"]):
        m = e["metrics"]
        lines.append(
            f"| {name} | {e['accuracy']:.1f} | {m['counterfactual_by_type']['min_type_accuracy']:.1f} | "
            f"{m['counterfactual_by_size']['min_size_accuracy']:.1f} | {m['rule_order']['shuffled_order_accuracy']:.1f} | "
            f"{e['rank_proxy']:+.1f} | {e.get('paired_sd_rank_proxy', float('nan')):.2f} | "
            f"{(e.get('z') if e.get('z') is not None else float('nan')):+.1f} | "
            f"{e.get('wins_vs_ref', '-')}/{e.get('losses_vs_ref', '-')} | {e.get('mcnemar_p', float('nan')):.2g} |")
    if det:
        lines += ["", "Greedy generations, this job vs the earlier hardening job (same prompts): " +
                  ", ".join(f"{m}: {v['identical_text']}/{v['compared']} identical" for m, v in det.items())]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
