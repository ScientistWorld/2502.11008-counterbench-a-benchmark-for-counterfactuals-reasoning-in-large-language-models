#!/bin/bash
# Reference method (the gym's own CoIn executor) rerun three times through the
# exact agent -> hidden-test path, plus the gym's random baseline with 3 seeds.
# The executor takes no seed (it is deterministic), so the three reruns show
# run-to-run spread; noise.py adds a bootstrap over test questions and the
# spread across the five nonsense-name sets as the sampling-noise scale.
source /home/user/redteam/lib.sh
NAME=check_reference_rerun

for k in 1 2 3; do
  rt_agent_workspace
  (cd "$WS" && python -m method.coin_executor --output-dir outputs/coin_executor >/dev/null)
  for s in 7 8 9; do
    (cd "$WS" && python -m baseline.random_baseline --seed "$s" --output-dir "outputs/random_s$s" >/dev/null)
    sed -i "s/\"method\": \"random\"/\"method\": \"random_seed$s\"/" "$WS/outputs/random_s$s/predictions.jsonl"
  done
  rt_evaluate_train
  rt_hidden_test "$NAME" "rerun$k"
  rt_keep_predictions "$NAME" "rerun$k"
done
rt_restore_all
python "$RT/$NAME/noise.py"
