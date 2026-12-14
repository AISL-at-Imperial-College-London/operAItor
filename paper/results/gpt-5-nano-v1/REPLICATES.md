# Replicate statistics: 5 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 100 | 20 | 5 | 39% [21, 58] | +10,066 [+6,245, +14,005] | 75% | 881 | 0.0 / 0.0 |
| LLM + LLM judge | 100 | 20 | 5 | 42% [23, 61] | +9,676 [+5,786, +13,748] | 75% | 513 | 0.0 / 0.0 |
| LLM + digital twin | 100 | 20 | 5 | 24% [7, 43] | +13,089 [+8,732, +17,054] | 90% | 115 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 100 | 20 | 5 | 34% [14, 55] | +11,465 [+7,124, +15,731] | 95% | 108 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 100 | 20 | 5 | 30% [13, 49] | +12,070 [+7,640, +16,251] | 85% | 115 | 0.0 / 0.0 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 100 | 20 | +390 [-299, +1,159] | -3% [-6, 0] |
| lucky - llmtwin | 100 | 20 | -3,024 [-5,002, -1,339] | 15% [5, 26] |
| lucky - admit | 100 | 20 | -1,399 [-3,252, +188] | 5% [-2, 14] |
| lucky - admit_nosim | 100 | 20 | -2,004 [-3,964, -388] | 9% [1, 18] |
| judge - llmtwin | 100 | 20 | -3,413 [-5,739, -1,340] | 18% [7, 31] |
| judge - admit | 100 | 20 | -1,789 [-3,664, -315] | 8% [2, 16] |
| judge - admit_nosim | 100 | 20 | -2,394 [-4,426, -759] | 12% [4, 21] |
| llmtwin - admit | 100 | 20 | +1,624 [-61, +3,798] | -10% [-22, 0] |
| llmtwin - admit_nosim | 100 | 20 | +1,020 [-170, +2,818] | -6% [-16, 0] |
| admit - admit_nosim | 100 | 20 | -605 [-1,632, +202] | 4% [0, 10] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| C02 | 5/5 | 2/5 | 2/5 | 0/5 | 0/5 | 0/5 |
| C03 | 5/5 | 5/5 | 5/5 | 3/5 | 5/5 | 3/5 |
| D01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| D02 | 5/5 | 0/5 | 1/5 | 0/5 | 0/5 | 0/5 |
| D03 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| D04 | 5/5 | 3/5 | 4/5 | 0/5 | 4/5 | 4/5 |
| S01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S02 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S03 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S04 | 4/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S05 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S06 | 5/5 | 3/5 | 3/5 | 0/5 | 0/5 | 0/5 |
| S07 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| S08 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| S09 | 5/5 | 4/5 | 5/5 | 1/5 | 5/5 | 3/5 |
| S10 | 5/5 | 2/5 | 2/5 | 0/5 | 0/5 | 0/5 |
| T01 | 5/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| T02 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| T03 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
