#!/bin/bash
# Paper's baseline: standard prompting of a local LLM (Qwen2.5-1.5B-Instruct), greedy.
source /home/user/redteam/lib.sh
NAME=variant_llm_standard_qwen25_1p5b
rt_agent_workspace
rt_random_baseline
python "$RT/llm_runner.py" --model "$WS/shared/models/Qwen2.5-1.5B-Instruct" --prompt standard --max-new-tokens 128
rt_evaluate_train
rt_hidden_test "$NAME"
rt_keep_predictions "$NAME"
rt_restore_all
