# Replicate statistics: 3 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 60 | 20 | 3 | 62% [42, 82] | +6,155 [+2,153, +10,490] | 90% | 9 | 0.0 / 0.0 |
| LLM + LLM judge | 60 | 20 | 3 | 73% [53, 92] | +3,855 [+361, +7,717] | 95% | 0 | 0.0 / 0.0 |
| LLM + digital twin | 60 | 20 | 3 | 60% [40, 80] | +6,526 [+2,535, +10,801] | 85% | 14 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 60 | 20 | 3 | 42% [22, 62] | +10,504 [+6,061, +14,855] | 85% | 8 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 60 | 20 | 3 | 38% [18, 60] | +11,017 [+6,351, +15,594] | 95% | 9 | 0.0 / 0.0 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 60 | 20 | +2,300 [+160, +5,124] | -12% [-25, -2] |
| lucky - llmtwin | 60 | 20 | -371 [-1,120, +55] | 2% [0, 5] |
| lucky - admit | 60 | 20 | -4,349 [-7,355, -1,692] | 20% [7, 35] |
| lucky - admit_nosim | 60 | 20 | -4,862 [-8,624, -1,743] | 23% [8, 42] |
| judge - llmtwin | 60 | 20 | -2,671 [-5,425, -527] | 13% [3, 27] |
| judge - admit | 60 | 20 | -6,649 [-10,507, -3,141] | 32% [15, 50] |
| judge - admit_nosim | 60 | 20 | -7,162 [-11,477, -3,208] | 35% [17, 55] |
| llmtwin - admit | 60 | 20 | -3,978 [-7,011, -1,525] | 18% [7, 33] |
| llmtwin - admit_nosim | 60 | 20 | -4,491 [-7,903, -1,593] | 22% [8, 38] |
| admit - admit_nosim | 60 | 20 | -513 [-1,594, +266] | 3% [0, 8] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| C02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| C03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| D01 | 3/3 | 3/3 | 3/3 | 2/3 | 1/3 | 0/3 |
| D02 | 3/3 | 0/3 | 3/3 | 0/3 | 0/3 | 0/3 |
| D03 | 3/3 | 2/3 | 3/3 | 2/3 | 0/3 | 0/3 |
| D04 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S01 | 3/3 | 3/3 | 3/3 | 3/3 | 1/3 | 0/3 |
| S02 | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 |
| S03 | 3/3 | 2/3 | 3/3 | 2/3 | 0/3 | 0/3 |
| S04 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 | 2/3 |
| S05 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S06 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S07 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S08 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S09 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S10 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T01 | 3/3 | 0/3 | 2/3 | 0/3 | 0/3 | 0/3 |
| T02 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| T03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
