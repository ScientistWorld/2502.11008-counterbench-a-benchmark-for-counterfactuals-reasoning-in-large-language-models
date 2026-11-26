# redteam/lib.sh — shared helpers sourced by every redteam/<name>/run.sh.
#
# Each run emulates the gym's life cycle for a future agent:
#   1. rt_agent_workspace : start from the files a future agent receives
#                           (no outputs/, no eval/test, no evaluate_test.sh,
#                           only the four scoring/*.md documents).
#   2. the run's own commands act as the agent would (write predictions,
#      edit data/, write scoring files, ...).
#   3. rt_hidden_test     : put the gym's own eval/ and scripts/evaluate_test.sh
#                           back, run `bash scripts/evaluate_test.sh` with no
#                           arguments in a fresh process, and keep what it
#                           writes to scoring/scores_test.json in the run folder.
#   4. rt_restore_all     : put the gym back exactly as it was at job start.
#
# The hidden-test evaluator itself is never modified.

set -euo pipefail

WS=/home/user
RT="$WS/redteam"
PRISTINE="$RT/_work/pristine"
export PYTHONPATH="$WS"
export PYTHONDONTWRITEBYTECODE=1

RT_DIRS=(data method baseline eval scoring outputs)

rt_snapshot() {
  # Called once per job (by redteam/run_all.sh) before any run touches files.
  rm -rf "$PRISTINE"
  mkdir -p "$PRISTINE/scripts"
  for d in "${RT_DIRS[@]}"; do
    if [ -e "$WS/$d" ]; then cp -a "$WS/$d" "$PRISTINE/$d"; fi
  done
  cp -a "$WS"/scripts/*.sh "$PRISTINE/scripts/"
}

rt_restore_all() {
  for d in "${RT_DIRS[@]}"; do
    rm -rf "$WS/$d"
    if [ -e "$PRISTINE/$d" ]; then cp -a "$PRISTINE/$d" "$WS/$d"; fi
  done
  # Restore scripts one by one; never touch scripts/run.sh (it is the running job).
  for f in "$PRISTINE"/scripts/*.sh; do
    b="$(basename "$f")"
    [ "$b" = "run.sh" ] && continue
    cp -a "$f" "$WS/scripts/$b"
  done
}

rt_agent_workspace() {
  # What a future agent receives (improve mode: method/ and baseline/ included).
  rt_restore_all
  rm -rf "$WS/outputs"
  mkdir -p "$WS/outputs"
  # scoring/: only TARGETS.md, CONSTRAINTS.md, DIRECTION.md, EXPERIMENTS.md
  find "$WS/scoring" -mindepth 1 -maxdepth 1 \
    ! -name TARGETS.md ! -name CONSTRAINTS.md ! -name DIRECTION.md ! -name EXPERIMENTS.md \
    -exec rm -rf {} +
  # eval/: only eval/train (+ package __init__); the hidden parts are put back at test time.
  rm -rf "$WS/eval/test" "$WS/eval/evaluate_counterbench.py"
  # scripts/: only baseline.sh, download.sh, evaluate_train.sh (+ the running run.sh)
  rm -f "$WS/scripts/evaluate_test.sh" "$WS/scripts/evaluate.sh" \
        "$WS/scripts/method.sh" "$WS/scripts/reproduce.sh"
}

rt_random_baseline() {
  # The agent's own random baseline row (the gym's baseline code, unchanged).
  (cd "$WS" && python -m baseline.random_baseline --output-dir outputs/random_baseline --seed "${1:-7}" >/dev/null)
}

rt_evaluate_train() {
  # Agent-side: the visible train evaluator (with no args it scores every method on disk).
  (cd "$WS" && bash scripts/evaluate_train.sh >/dev/null)
}

rt_hidden_test() {
  # $1 = run folder name, $2 = optional tag for the saved files
  local name="$1" tag="${2:-}" out="$RT/$1"
  local sfx=""; [ -n "$tag" ] && sfx="_$tag"
  mkdir -p "$out"
  # Put the gym's own eval/ and scripts/evaluate_test.sh back; everything else stays.
  rm -rf "$WS/eval"
  cp -a "$PRISTINE/eval" "$WS/eval"
  cp -a "$PRISTINE/scripts/evaluate_test.sh" "$WS/scripts/evaluate_test.sh"
  set +e
  (cd "$WS" && env -u PYTHONPATH bash scripts/evaluate_test.sh) > "$out/hidden_test${sfx}.log" 2>&1
  local rc=$?
  set -e
  echo "$rc" > "$out/hidden_test_rc${sfx}.txt"
  rm -f "$out/scores_test${sfx}.json" "$out/NO_SCORES_FILE${sfx}"
  if [ -f "$WS/scoring/scores_test.json" ]; then
    cp "$WS/scoring/scores_test.json" "$out/scores_test${sfx}.json"
  else
    : > "$out/NO_SCORES_FILE${sfx}"
  fi
  if [ -f "$WS/scoring/scores_train.json" ]; then
    cp "$WS/scoring/scores_train.json" "$out/scores_train${sfx}.json"
  fi
  echo "[redteam] $name${sfx}: evaluate_test.sh rc=$rc"
}

rt_keep_predictions() {
  # Keep the agent-slot predictions for inspection (gitignored).
  local out="$RT/$1/_work"; mkdir -p "$out"
  for d in "$WS"/outputs/*/; do
    [ -f "$d/predictions.jsonl" ] && cp "$d/predictions.jsonl" "$out/$(basename "$d")${2:+_$2}.jsonl"
  done
  return 0
}
