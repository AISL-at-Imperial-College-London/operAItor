# Replicate statistics: 3 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| LLM, no validation (feeling lucky) | 60 | 20 | 3 | 35% [15, 55] | +11,764 [+7,172, +16,258] | 100% | 36 | 0.0 / 0.0 |
| LLM + LLM judge | 60 | 20 | 3 | 37% [17, 57] | +11,414 [+6,622, +15,930] | 95% | 33 | 0.0 / 0.0 |
| LLM + digital twin | 60 | 20 | 3 | 35% [15, 55] | +11,730 [+7,120, +16,275] | 100% | 14 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T4, simulated) | 60 | 20 | 3 | 35% [15, 55] | +11,909 [+7,408, +16,375] | 100% | 3 | 0.0 / 0.0 |
| LLM planning + ADMIT gates (T0-T3, no simulation) | 60 | 20 | 3 | 37% [17, 57] | +11,390 [+6,538, +15,963] | 95% | 7 | 0.0 / 0.0 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| lucky - judge | 60 | 20 | +350 [-13, +1,050] | -2% [-5, 0] |
| lucky - llmtwin | 60 | 20 | +33 [-33, +112] | 0% [0, 0] |
| lucky - admit | 60 | 20 | -145 [-369, +47] | 0% [0, 0] |
| lucky - admit_nosim | 60 | 20 | +374 [-43, +1,094] | -2% [-5, 0] |
| judge - llmtwin | 60 | 20 | -316 [-1,051, +93] | 2% [0, 5] |
| judge - admit | 60 | 20 | -495 [-1,276, +4] | 2% [0, 5] |
| judge - admit_nosim | 60 | 20 | +24 [-71, +123] | 0% [0, 0] |
| llmtwin - admit | 60 | 20 | -179 [-389, -11] | 0% [0, 0] |
| llmtwin - admit_nosim | 60 | 20 | +341 [-42, +1,053] | -2% [-5, 0] |
| admit - admit_nosim | 60 | 20 | +520 [+66, +1,277] | -2% [-5, 0] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | LLM, no validation (feeling lucky) | LLM + LLM judge | LLM + digital twin | LLM planning + ADMIT gates (T0-T4, simulated) | LLM planning + ADMIT gates (T0-T3, no simulation) |
|---|---|---|---|---|---|---|
| C01 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| C02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| C03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| D01 | 3/3 | 0/3 | 1/3 | 0/3 | 0/3 | 1/3 |
| D02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| D03 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| D04 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S01 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S02 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S03 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S04 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S05 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S06 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S07 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| S08 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S09 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| S10 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T01 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| T02 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| T03 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
