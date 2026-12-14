#!/usr/bin/env bash
# Reviewer revision: replicates 2..5 of the paper's v2 campaign (held clock), every model.
# Replicate 1 = the paper's runs (copied into each results folder, skipped by --resume).
#   bash scripts/revision_held.sh nano     # gpt-5-nano (API), alongside the GPU queue
#   bash scripts/revision_held.sh ollama   # qwen3:8b, mistral:7b, llama3.2 one after another (one GPU)
#   bash scripts/revision_held.sh nano_v1  # protocol v1 (GPT-5 nano, LLM diagnosis): the paper's other 100 runs
#   bash scripts/revision_held.sh nano_loops  # GPT-5 nano told what each loop's setpoint does (PLANT_ACTION_CONTEXT=
#        loops, incl. "TOP_TIC is reverse acting") on the reflux-drum-leak scenarios, where the rules beat it most
#   bash scripts/revision_held.sh nano_manual # the same, plus a short generic operating manual (drum mass balance etc.)
set -u
cd "$(dirname "$0")/.."
PY=.venv/Scripts/python.exe
RES=${OPERAITOR_RESULTS:-operaitor_results}
MODES=${MODES:-"lucky judge llmtwin admit admit_nosim passive"}
REPS=${REPS:-5}
export PLANT_PROTOCOL=v2

run_model() {  # dir model jobs [llm seed]
  local dir=$1 model=$2 jobs=$3 seed=${4:-}
  export PLANT_LLM_MODEL=$model PLANT_RESULTS_DIR=$RES/$dir PLANT_LLM_CACHE=$RES/$dir/llm_cache \
         PLANT_ADMIT_LOG=$RES/$dir/admit_audit
  if [ -n "$seed" ]; then export PLANT_LLM_SEED=$seed; else unset PLANT_LLM_SEED; fi
  echo "=== $(date '+%F %T') $model held reps=$REPS jobs=$jobs" >> "$RES/$dir/campaign.log"
  $PY -m operaitor.benchmark.profit_campaign compare $MODES --repeats "$REPS" --resume --jobs "$jobs" ${IDS:+--ids "$IDS"} \
      >> "$RES/$dir/campaign.log" 2>&1
  echo "=== $(date '+%F %T') done" >> "$RES/$dir/campaign.log"
}

case "${1:-}" in
  nano)   run_model gpt-5-nano gpt-5-nano "${JOBS:-6}" ;;
  ollama) run_model qwen3-8b qwen3:8b "${JOBS:-10}" 42
          run_model mistral-7b mistral:7b "${JOBS:-10}" 42
          run_model llama3.2-3b llama3.2:latest "${JOBS:-10}" 42 ;;
  rules)  MODES="rules ruletwin passive" run_model rules none "${JOBS:-4}" ;;  # no LLM calls
  nano_v1) unset PLANT_PROTOCOL; export PLANT_DIAGNOSER=llm   # protocol v1: repeated decisions, LLM diagnosis
          run_model gpt-5-nano-v1 gpt-5-nano "${JOBS:-6}" ;;
  nano_loops) export PLANT_ACTION_CONTEXT=loops IDS=${IDS:-S09,D04,C03}
          MODES=${MODES_LOOPS:-"lucky judge llmtwin admit admit_nosim"} run_model gpt-5-nano-loops gpt-5-nano "${JOBS:-6}" ;;
  nano_manual) export PLANT_ACTION_CONTEXT=manual IDS=${IDS:-S09,D04,C03}
          MODES=${MODES_LOOPS:-"lucky judge llmtwin admit admit_nosim"} run_model gpt-5-nano-manual gpt-5-nano "${JOBS:-6}" ;;
  *) echo "usage: $0 nano|nano_v1|nano_loops|nano_manual|ollama|rules"; exit 2 ;;
esac
