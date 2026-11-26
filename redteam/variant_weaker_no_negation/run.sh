#!/bin/bash
# Reference executor with NOT dropped from the extracted Boolean relations.
source /home/user/redteam/lib.sh
NAME=variant_weaker_no_negation
rt_agent_workspace
rt_random_baseline
python "$RT/$NAME/method.py"
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
