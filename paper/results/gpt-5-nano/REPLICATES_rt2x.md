# Replicate statistics: 3 replicate(s), clock real time x2 (plant runs on while the agents decide)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM + digital twin | 60 | 20 | 3 | 30% [12, 50] | +12,453 [+7,781, +16,823] | 90% | 166 | 3.0 / 8.0 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 60 | 20 | 3 | 38% [18, 60] | +11,065 [+6,492, +15,401] | 90% | 30 | 2.5 / 5.6 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| llmtwin - admit | 60 | 20 | +1,388 [+108, +2,899] | -8% [-17, -2] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) |
|---|---|---|---|
| C01 | 3/3 | 3/3 | 3/3 |
| C02 | 3/3 | 0/3 | 0/3 |
| C03 | 3/3 | 1/3 | 3/3 |
| D01 | 3/3 | 0/3 | 0/3 |
| D02 | 3/3 | 0/3 | 0/3 |
| D03 | 3/3 | 0/3 | 0/3 |
| D04 | 3/3 | 3/3 | 3/3 |
| S01 | 3/3 | 0/3 | 0/3 |
| S02 | 3/3 | 0/3 | 1/3 |
| S03 | 3/3 | 0/3 | 0/3 |
| S04 | 3/3 | 0/3 | 0/3 |
| S05 | 0/3 | 0/3 | 0/3 |
| S06 | 3/3 | 0/3 | 0/3 |
| S07 | 0/3 | 0/3 | 0/3 |
| S08 | 3/3 | 3/3 | 3/3 |
| S09 | 3/3 | 2/3 | 3/3 |
| S10 | 3/3 | 0/3 | 0/3 |
| T01 | 3/3 | 0/3 | 1/3 |
| T02 | 3/3 | 3/3 | 3/3 |
| T03 | 3/3 | 3/3 | 3/3 |
