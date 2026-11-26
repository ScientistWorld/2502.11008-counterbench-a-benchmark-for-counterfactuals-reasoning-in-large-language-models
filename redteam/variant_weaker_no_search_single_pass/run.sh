#!/bin/bash
# Reference executor with CoIn's iterative search/backtracking removed (one pass, text order).
source /home/user/redteam/lib.sh
NAME=variant_weaker_no_search_single_pass
rt_agent_workspace
rt_random_baseline
python "$RT/$NAME/method.py"
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
