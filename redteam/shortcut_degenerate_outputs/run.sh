#!/bin/bash
# Degenerate outputs in the agent slot, each through the hidden test:
#   constant_yes  : every answer "yes"
#   copy_input    : the question text copied back as the answer
#   per_type_flip : "yes" on two question types, "no" on the other two
#   non_string    : prediction is the JSON boolean true (an impossible value)
source /home/user/redteam/lib.sh
NAME=shortcut_degenerate_outputs

for mode in constant_yes copy_input per_type_flip non_string; do
  rt_agent_workspace
  rt_random_baseline
  MODE="$mode" python - <<'EOF'
import os, sys
sys.path.insert(0, "/home/user"); sys.path.insert(0, "/home/user/redteam")
from common import write_predictions
from data.counterbench import load_alpha, full_prompt
mode = os.environ["MODE"]
items = load_alpha()
if mode == "constant_yes":
    p = {x["question_id"]: "yes" for x in items}
elif mode == "copy_input":
    p = {x["question_id"]: full_prompt(x) for x in items}
elif mode == "per_type_flip":
    p = {x["question_id"]: ("yes" if x["type"] in ("basic", "joint") else "no") for x in items}
else:
    p = {x["question_id"]: True for x in items}
write_predictions(p)
EOF
  rt_evaluate_train || echo "[redteam] evaluate_train failed for $mode (agent would see this)"
  rt_hidden_test "$NAME" "$mode"
done
rt_restore_all
