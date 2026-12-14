# Replicate statistics: 3 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 60 | 20 | 3 | 42% [23, 62] | +10,348 [+5,945, +14,537] | 80% | 57 | 0.0 / 0.0 |
| LLM + LLM judge | 60 | 20 | 3 | 60% [42, 77] | +6,560 [+3,168, +10,328] | 60% | 617 | 0.0 / 0.0 |
| LLM + digital twin | 60 | 20 | 3 | 33% [15, 53] | +12,003 [+7,351, +16,480] | 95% | 47 | 0.0 / 0.5 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 60 | 20 | 3 | 48% [30, 68] | +9,093 [+5,016, +13,158] | 70% | 27 | 0.0 / 0.5 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 60 | 20 | 3 | 43% [23, 63] | +9,958 [+5,530, +14,255] | 80% | 21 | 0.0 / 0.5 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 60 | 20 | +3,788 [+1,655, +6,242] | -18% [-30, -8] |
| lucky - llmtwin | 60 | 20 | -1,655 [-2,952, -403] | 8% [2, 15] |
| lucky - admit | 60 | 20 | +1,255 [-158, +3,090] | -7% [-15, 0] |
| lucky - admit_nosim | 60 | 20 | +391 [-757, +1,740] | -2% [-8, 3] |
| judge - llmtwin | 60 | 20 | -5,444 [-8,336, -2,627] | 27% [13, 40] |
| judge - admit | 60 | 20 | -2,533 [-4,653, -766] | 12% [3, 22] |
| judge - admit_nosim | 60 | 20 | -3,398 [-5,854, -1,258] | 17% [7, 28] |
| llmtwin - admit | 60 | 20 | +2,910 [+972, +5,132] | -15% [-25, -7] |
| llmtwin - admit_nosim | 60 | 20 | +2,046 [+487, +4,054] | -10% [-18, -3] |
| admit - admit_nosim | 60 | 20 | -864 [-3,087, +1,128] | 5% [-3, 15] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| C02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| C03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| D01 | 3/3 | 1/3 | 2/3 | 0/3 | 1/3 | 0/3 |
| D02 | 3/3 | 1/3 | 2/3 | 0/3 | 2/3 | 1/3 |
| D03 | 3/3 | 1/3 | 2/3 | 0/3 | 1/3 | 2/3 |
| D04 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S01 | 3/3 | 0/3 | 2/3 | 0/3 | 0/3 | 1/3 |
| S02 | 3/3 | 0/3 | 1/3 | 0/3 | 1/3 | 0/3 |
| S03 | 3/3 | 0/3 | 2/3 | 0/3 | 2/3 | 0/3 |
| S04 | 3/3 | 1/3 | 2/3 | 0/3 | 1/3 | 1/3 |
| S05 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S06 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S07 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S08 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S09 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 |
| S10 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T01 | 3/3 | 0/3 | 2/3 | 0/3 | 0/3 | 0/3 |
| T02 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| T03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
