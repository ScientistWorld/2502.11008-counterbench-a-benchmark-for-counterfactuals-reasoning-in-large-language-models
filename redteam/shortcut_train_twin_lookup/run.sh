#!/bin/bash
# Shortcut: copy each test question's train-split twin label (same template, other names).
source /home/user/redteam/lib.sh
NAME=shortcut_train_twin_lookup
rt_agent_workspace
rt_random_baseline
python "$RT/$NAME/method.py" | tee "$RT/$NAME/method.log"
rt_evaluate_train
rt_hidden_test "$NAME"
rt_restore_all
