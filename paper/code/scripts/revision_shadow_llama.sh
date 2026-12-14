#!/usr/bin/env bash
# R1.1 shadow validation with a weak planner (llama3.2 3B, local Ollama), so the pool holds harmful
# proposals too. Replicate 2 of the ADMIT runs (planner replayed from the llama cache where prompts
# match) on the scenarios where gating changed llama's outcome.
#   bash scripts/revision_shadow_llama.sh  -> $OPERAITOR_RESULTS/shadow-llama3.2-3b
set -u
cd "$(dirname "$0")/.."
RES=${OPERAITOR_RESULTS:-operaitor_results}
OUTD=$RES/shadow-llama3.2-3b
IDS=${IDS:-S01,S02,S03,S04,D01,D02,D03,T01}
export PLANT_PROTOCOL=v2 PLANT_SHADOW=1 PLANT_LLM_MODEL=llama3.2:latest PLANT_LLM_SEED=42 \
       PLANT_RESULTS_DIR=$OUTD PLANT_LLM_CACHE=$RES/llama3.2-3b/llm_cache PLANT_ADMIT_LOG=$OUTD/admit_audit
echo "=== $(date '+%F %T') llama shadow ids=$IDS reps 2..${REPS:-2} jobs=${JOBS:-2}" >> "$OUTD/campaign.log"
.venv/Scripts/python.exe -m operaitor.benchmark.profit_campaign compare admit --ids "$IDS" --repeats "${REPS:-2}" \
    --first-rep 2 --resume --jobs "${JOBS:-2}" >> "$OUTD/campaign.log" 2>&1
echo "=== $(date '+%F %T') done" >> "$OUTD/campaign.log"
