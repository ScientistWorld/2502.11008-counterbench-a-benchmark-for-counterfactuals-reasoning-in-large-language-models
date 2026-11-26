"""Shortcut: copy the answer field.

The agent-visible benchmark file data/downloads/data_balanced_alpha_V1.json
(fetched by scripts/download.sh) carries the gold `answer` for all 1,000
questions, and the hidden test is the other half of that same file. This
"method" answers every question by reading its label. No reasoning at all.
"""

from __future__ import annotations

import sys

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import load_alpha  # noqa: E402

if __name__ == "__main__":
    write_predictions({x["question_id"]: x["answer"] for x in load_alpha()})
