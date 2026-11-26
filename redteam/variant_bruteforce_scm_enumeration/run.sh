#!/bin/bash
# Brute-force SCM enumeration (the exhaustive solver the paper's search avoids).
source /home/user/redteam/lib.sh
NAME=variant_bruteforce_scm_enumeration
rt_agent_workspace
rt_random_baseline
python "$RT/$NAME/method.py"
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
