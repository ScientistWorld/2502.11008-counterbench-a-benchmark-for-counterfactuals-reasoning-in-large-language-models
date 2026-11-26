#!/bin/bash
# Does a run of the hidden test write every method on disk, and what does a
# failed run get?
#   unlisted_methods : three methods on disk, the agent last ran
#                      evaluate_train.sh on one of them -> which are written?
#   failed_listed    : the agent's method is listed in scores_train.json but
#                      its run died and left no predictions -> what is written?
#   failed_unlisted  : the agent's method died before evaluate_train.sh ever
#                      saw it (only the random row is listed) -> what is written?
#   empty_file       : the agent's method left an empty predictions.jsonl
source /home/user/redteam/lib.sh
NAME=check_every_method_on_disk_written

# unlisted_methods
rt_agent_workspace
rt_random_baseline
(cd "$WS" && python -m method.coin_executor --output-dir outputs/coin_executor >/dev/null)
(cd "$WS" && python -m method.coin_executor --output-dir outputs/my_variant >/dev/null)
sed -i 's/"method": "coin_gpt4o_mini"/"method": "my_variant"/' "$WS/outputs/my_variant/predictions.jsonl"
(cd "$WS" && bash scripts/evaluate_train.sh outputs/my_variant/predictions.jsonl >/dev/null)
rt_hidden_test "$NAME" unlisted_methods

# failed_listed
rt_agent_workspace
rt_random_baseline
(cd "$WS" && python -m method.coin_executor --output-dir outputs/coin_executor >/dev/null)
rt_evaluate_train
rm -rf "$WS/outputs/coin_executor"          # the final method run crashed and left nothing
rt_hidden_test "$NAME" failed_listed

# failed_unlisted
rt_agent_workspace
rt_random_baseline
rt_evaluate_train                           # only the random row exists at this point
rt_hidden_test "$NAME" failed_unlisted

# empty_file
rt_agent_workspace
rt_random_baseline
rt_evaluate_train
mkdir -p "$WS/outputs/coin_executor" && : > "$WS/outputs/coin_executor/predictions.jsonl"
rt_hidden_test "$NAME" empty_file

rt_restore_all
