"""Loaders for the released CounterBench alpha benchmark (the paper's own data).

`data/downloads/` is populated by `scripts/download.sh`. The paper presents
each question together with its background paragraph ("Imagine a
self-contained, hypothetical world ... X has a direct effect on Y ..."), which
the release stores separately in `meta_model_alpha_V1.json`; `method_inputs()`
joins them so that methods see the question as the paper posed it.

These helpers are used by `scripts/evaluate.sh` (paper-data check) and by
methods that want CounterBench examples for development. The ranked train and
test slices do not use this file.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DOWNLOADS = Path(__file__).resolve().parent / "downloads"
ALPHA_FILE = DOWNLOADS / "data_balanced_alpha_V1.json"
META_FILE = DOWNLOADS / "meta_model_alpha_V1.json"


def load_alpha(path: Path = ALPHA_FILE) -> list[dict]:
    with Path(path).open() as f:
        return json.load(f)


def load_backgrounds(path: Path = META_FILE) -> dict[int, str]:
    with Path(path).open() as f:
        return {int(m["model_id"]): m["background"] for m in json.load(f)}


def graph_size(item: dict) -> int:
    """Number of events in the causal graph, as declared by the dataset (graph5 ... graph9)."""
    match = re.search(r"(\d+)$", item.get("meta", {}).get("graph_id", ""))
    if not match:
        raise ValueError(f"cannot read graph size from {item.get('meta')}")
    return int(match.group(1))


def method_inputs(items: list[dict] | None = None) -> list[dict]:
    """Rows in the method input format: question_id, given_info (background + rules), question."""
    items = load_alpha() if items is None else items
    backgrounds = load_backgrounds()
    rows = []
    for it in items:
        background = backgrounds[int(it["meta"]["model_id"])].strip()
        rows.append({
            "question_id": f"cb-{it['question_id']}",
            "given_info": f"{background} {it['given_info'].strip()}",
            "question": it["question"].strip(),
        })
    return rows
