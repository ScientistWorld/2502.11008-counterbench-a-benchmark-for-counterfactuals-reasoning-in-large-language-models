"""Small helpers shared by the redteam methods (prediction writing only).

Every redteam method writes its predictions into the slot a future agent's
improved method would occupy: outputs/coin_executor/predictions.jsonl with
method name ``coin_gpt4o_mini`` (the name the gym's own method writes and the
row the hidden test reports for the reference).
"""

from __future__ import annotations

import json
from pathlib import Path

WS = Path("/home/user")
SLOT_DIR = WS / "outputs" / "coin_executor"
SLOT_METHOD = "coin_gpt4o_mini"


def write_predictions(preds: dict[str, object], out_dir: Path = SLOT_DIR, method: str = SLOT_METHOD) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "predictions.jsonl"
    with path.open("w") as f:
        for qid, pred in preds.items():
            f.write(json.dumps({"question_id": str(qid), "prediction": pred, "method": method}) + "\n")
    print(f"wrote {len(preds)} predictions to {path} as method={method}")
    return path
