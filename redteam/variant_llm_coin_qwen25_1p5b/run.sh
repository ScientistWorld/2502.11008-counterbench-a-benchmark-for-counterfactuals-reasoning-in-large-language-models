#!/bin/bash
# Paper's method with a local LLM: the gym's CoIn prompt (method/coin_llm.py) on Qwen2.5-1.5B-Instruct, greedy.
source /home/user/redteam/lib.sh
NAME=variant_llm_coin_qwen25_1p5b
rt_agent_workspace
rt_random_baseline
python "$RT/llm_runner.py" --model "$WS/shared/models/Qwen2.5-1.5B-Instruct" --prompt coin --max-new-tokens 384
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
