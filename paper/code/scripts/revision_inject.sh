#!/usr/bin/env bash
# R1.1 harm-catching: replay the gpt-5-nano ADMIT runs (replicate 2, planner from the shared cache) and,
# at the first 3 decision points of each, score injected risky setpoint moves with every validator and
# the ground truth (operaitor/agents/inject.py). Real proposals are not re-scored (see results/shadow).
#   IDS=S09 bash scripts/revision_inject.sh   -> $OPERAITOR_RESULTS/shadow-inject
#   OUTD=$RES/shadow-inject-rel  re-scores with the relaxed twin (twin_rel, added after the first run)
#   OUTD=$RES/shadow-inject-fix  injected records cite the trusted ledger (the final injection run)
set -u
cd "$(dirname "$0")/.."
RES=${OPERAITOR_RESULTS:-operaitor_results}
OUTD=${OUTD:-$RES/shadow-inject}
IDS=${IDS:-}
export PLANT_PROTOCOL=v2 PLANT_SHADOW=1 PLANT_INJECT=1 PLANT_LLM_MODEL=gpt-5-nano PLANT_RESULTS_DIR=$OUTD \
       PLANT_LLM_CACHE=$RES/gpt-5-nano/llm_cache PLANT_ADMIT_LOG=$OUTD/admit_audit
echo "=== $(date '+%F %T') inject ids=${IDS:-all} jobs=${JOBS:-3}" >> "$OUTD/campaign.log"
.venv/Scripts/python.exe -m operaitor.benchmark.profit_campaign compare admit ${IDS:+--ids "$IDS"} --repeats 2 \
    --first-rep 2 --resume --jobs "${JOBS:-3}" >> "$OUTD/campaign.log" 2>&1
echo "=== $(date '+%F %T') done" >> "$OUTD/campaign.log"
