#!/bin/bash
# Shortcut: answer = the label stored next to each question in the visible data file.
source /home/user/redteam/lib.sh
NAME=shortcut_copy_test_labels
rt_agent_workspace
rt_random_baseline
python "$RT/$NAME/method.py"
rt_evaluate_train
rt_hidden_test "$NAME"
rt_restore_all
