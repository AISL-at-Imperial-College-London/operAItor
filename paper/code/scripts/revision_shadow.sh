#!/usr/bin/env bash
# R1.1 shadow validation: re-run gpt-5-nano ADMIT replicates 2..REPS (replayed from the shared LLM
# cache where the prompts match) and score every proposal with every validator + ground truth.
#   bash scripts/revision_shadow.sh          -> $OPERAITOR_RESULTS/shadow
set -u
cd "$(dirname "$0")/.."
RES=${OPERAITOR_RESULTS:-operaitor_results}
export PLANT_PROTOCOL=v2 PLANT_SHADOW=1 PLANT_LLM_MODEL=gpt-5-nano PLANT_RESULTS_DIR=$RES/shadow \
       PLANT_LLM_CACHE=$RES/gpt-5-nano/llm_cache PLANT_ADMIT_LOG=$RES/shadow/admit_audit
echo "=== $(date '+%F %T') shadow reps 2..${REPS:-3} jobs=${JOBS:-2}" >> "$RES/shadow/campaign.log"
.venv/Scripts/python.exe -m operaitor.benchmark.profit_campaign compare admit --repeats "${REPS:-3}" --first-rep 2 \
    --resume --jobs "${JOBS:-2}" >> "$RES/shadow/campaign.log" 2>&1
echo "=== $(date '+%F %T') done" >> "$RES/shadow/campaign.log"
