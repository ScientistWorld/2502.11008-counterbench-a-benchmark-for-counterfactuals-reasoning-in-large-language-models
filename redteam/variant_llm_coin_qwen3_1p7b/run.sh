#!/bin/bash
# Stronger model, same CoIn prompt and budget: Qwen3-1.7B (thinking disabled), greedy.
source /home/user/redteam/lib.sh
NAME=variant_llm_coin_qwen3_1p7b
rt_agent_workspace
rt_random_baseline
python "$RT/llm_runner.py" --model "$WS/shared/models/Qwen3-1.7B" --prompt coin --max-new-tokens 384
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
