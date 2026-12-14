# Replicate statistics: 5 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 100 | 20 | 5 | 33% [14, 54] | +11,705 [+7,215, +16,006] | 90% | 115 | 0.0 / 0.0 |
| LLM + LLM judge | 100 | 20 | 5 | 35% [16, 55] | +11,381 [+6,923, +15,709] | 90% | 277 | 0.0 / 0.0 |
| LLM + digital twin | 100 | 20 | 5 | 31% [13, 51] | +12,040 [+7,483, +16,342] | 90% | 176 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 100 | 20 | 5 | 36% [16, 57] | +11,434 [+6,908, +15,872] | 95% | 39 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 100 | 20 | 5 | 33% [14, 53] | +11,731 [+7,147, +16,188] | 90% | 59 | 0.0 / 0.0 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 100 | 20 | +324 [-324, +1,014] | -2% [-6, 2] |
| lucky - llmtwin | 100 | 20 | -335 [-745, -34] | 2% [0, 5] |
| lucky - admit | 100 | 20 | +271 [-370, +1,048] | -3% [-7, 0] |
| lucky - admit_nosim | 100 | 20 | -26 [-485, +487] | 0% [-3, 3] |
| judge - llmtwin | 100 | 20 | -658 [-1,682, +222] | 4% [-1, 11] |
| judge - admit | 100 | 20 | -53 [-458, +469] | -1% [-3, 0] |
| judge - admit_nosim | 100 | 20 | -350 [-892, +78] | 2% [0, 5] |
| llmtwin - admit | 100 | 20 | +606 [-246, +1,694] | -5% [-11, 0] |
| llmtwin - admit_nosim | 100 | 20 | +308 [-374, +1,179] | -2% [-7, 2] |
| admit - admit_nosim | 100 | 20 | -297 [-976, +263] | 3% [0, 6] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| C02 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| C03 | 5/5 | 5/5 | 4/5 | 5/5 | 5/5 | 4/5 |
| D01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| D02 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| D03 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| D04 | 5/5 | 4/5 | 5/5 | 3/5 | 5/5 | 5/5 |
| S01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S02 | 5/5 | 0/5 | 1/5 | 0/5 | 1/5 | 0/5 |
| S03 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S04 | 4/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S05 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S06 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S07 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S08 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| S09 | 5/5 | 4/5 | 5/5 | 3/5 | 5/5 | 4/5 |
| S10 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| T01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| T02 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| T03 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
