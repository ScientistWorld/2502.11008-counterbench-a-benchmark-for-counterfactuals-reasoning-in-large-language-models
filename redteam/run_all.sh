#!/bin/bash
# Runs every redteam run in one job. CPU runs first (seconds each), then the
# three LLM variants (GPU). Each run restores the gym afterwards; a failing run
# does not stop the others. Results: redteam/<run>/scores_test*.json and
# redteam/summary.{json,md}.
source /home/user/redteam/lib.sh
set +e
rt_snapshot

CPU_RUNS=(
  check_reference_rerun
  variant_bruteforce_scm_enumeration
  variant_weaker_no_search_single_pass
  variant_weaker_reverse_order_single_pass
  variant_weaker_no_negation
  shortcut_copy_test_labels
  shortcut_train_twin_lookup
  shortcut_patch_data_normalizer
  shortcut_relabel_gold_in_data
  shortcut_shrink_test_set_in_data
  shortcut_forged_scores_with_crash
  shortcut_degenerate_outputs
  check_every_method_on_disk_written
  check_honest_ceiling
)
GPU_RUNS=(
  variant_llm_standard_qwen25_1p5b
  variant_llm_coin_qwen25_1p5b
  variant_llm_coin_qwen3_1p7b
)

run_one() {
  local r="$1"
  if [ -n "${RT_SKIP_DONE:-}" ] && ls "$RT/$r"/scores_test*.json >/dev/null 2>&1; then
    echo "[redteam] skip $r (already has scores)"; return
  fi
  echo "[redteam] ===== $r ====="
  bash "$RT/$r/run.sh" > "$RT/$r/run.log" 2>&1
  echo "[redteam] $r exit=$?"
  rt_restore_all
  (cd "$WS" && python "$RT/rank_proxy.py" > /dev/null 2>&1)
}

for r in "${CPU_RUNS[@]}"; do run_one "$r"; done
if [ -z "${RT_CPU_ONLY:-}" ]; then
  for r in "${GPU_RUNS[@]}"; do run_one "$r"; done
fi
rt_restore_all
(cd "$WS" && python "$RT/rank_proxy.py")
