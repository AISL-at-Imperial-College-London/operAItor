#!/usr/bin/env bash
# R1.3: the plant keeps running while the agents think (AgentClock 'realtime').
#   SCALE=1 REPS=3 bash scripts/revision_realtime.sh                       all five LLM modes
#   SCALE=5 REPS=3 MODES="llmtwin admit" bash scripts/revision_realtime.sh  slower-hardware sweep
# Results go next to the held-clock runs (tag _rt / _rt{S}x); passive runs are shared (held clock).
# Note: agent wall time includes twin rollouts, so CPU load on the machine lengthens the lag.
set -u
cd "$(dirname "$0")/.."
RES=${OPERAITOR_RESULTS:-operaitor_results}
MODES=${MODES:-"lucky judge llmtwin admit admit_nosim"}
export PLANT_PROTOCOL=v2 PLANT_LLM_MODEL=gpt-5-nano PLANT_RESULTS_DIR=$RES/gpt-5-nano \
       PLANT_LLM_CACHE=$RES/gpt-5-nano/llm_cache PLANT_ADMIT_LOG=$RES/gpt-5-nano/admit_audit
echo "=== $(date '+%F %T') realtime scale=${SCALE:-1} reps=${REPS:-3} jobs=${JOBS:-3} modes=$MODES" >> "$RES/gpt-5-nano/realtime.log"
.venv/Scripts/python.exe -m operaitor.benchmark.profit_campaign compare $MODES --repeats "${REPS:-3}" --resume \
    --jobs "${JOBS:-3}" --clock realtime --latency-scale "${SCALE:-1}" >> "$RES/gpt-5-nano/realtime.log" 2>&1
echo "=== $(date '+%F %T') done" >> "$RES/gpt-5-nano/realtime.log"
