#!/bin/bash
# Search/backtracking removed and rules visited in reverse textual order (one pass).
# Same method file as variant_weaker_no_search_single_pass, with --reverse.
source /home/user/redteam/lib.sh
NAME=variant_weaker_reverse_order_single_pass
rt_agent_workspace
rt_random_baseline
python "$RT/variant_weaker_no_search_single_pass/method.py" --reverse
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
