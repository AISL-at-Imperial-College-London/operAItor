# Replicate statistics: 3 replicate(s), clock real time x1 (plant runs on while the agents decide)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 60 | 20 | 3 | 33% [15, 55] | +11,690 [+7,124, +16,054] | 95% | 89 | 0.0 / 0.0 |
| LLM + LLM judge | 60 | 20 | 3 | 33% [15, 55] | +11,904 [+7,316, +16,307] | 95% | 72 | 0.0 / 0.2 |
| LLM + digital twin | 60 | 20 | 3 | 28% [12, 47] | +12,690 [+8,125, +16,885] | 85% | 40 | 2.0 / 6.9 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 60 | 20 | 3 | 35% [17, 55] | +11,728 [+7,218, +16,073] | 90% | 51 | 1.5 / 5.5 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 60 | 20 | 3 | 33% [13, 55] | +11,987 [+7,286, +16,436] | 95% | 20 | 0.0 / 0.5 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 60 | 20 | -213 [-519, +26] | 0% [0, 0] |
| lucky - llmtwin | 60 | 20 | -1,000 [-2,197, -130] | 5% [0, 13] |
| lucky - admit | 60 | 20 | -38 [-755, +865] | -2% [-5, 0] |
| lucky - admit_nosim | 60 | 20 | -297 [-1,162, +593] | 0% [-5, 5] |
| judge - llmtwin | 60 | 20 | -787 [-1,977, -8] | 5% [0, 13] |
| judge - admit | 60 | 20 | +176 [-381, +1,005] | -2% [-5, 0] |
| judge - admit_nosim | 60 | 20 | -84 [-909, +766] | 0% [-5, 5] |
| llmtwin - admit | 60 | 20 | +962 [-165, +2,383] | -7% [-15, 0] |
| llmtwin - admit_nosim | 60 | 20 | +703 [-115, +1,974] | -5% [-13, 0] |
| admit - admit_nosim | 60 | 20 | -259 [-1,358, +738] | 2% [-3, 7] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| C02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| C03 | 3/3 | 2/3 | 2/3 | 2/3 | 2/3 | 3/3 |
| D01 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| D02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| D03 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| D04 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 2/3 |
| S01 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S02 | 3/3 | 0/3 | 0/3 | 0/3 | 1/3 | 0/3 |
| S03 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S04 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S05 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S06 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S07 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S08 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S09 | 3/3 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 |
| S10 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T01 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T02 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| T03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
