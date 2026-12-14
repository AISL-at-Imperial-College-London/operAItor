# Replicate statistics: 5 replicate(s), clock held (plant waits for the agents)

Runs are scenario x mode x replicate; replicate k uses sensor-noise seed 20260928 + k - 1 (and its own LLM seed from k = 2). Intervals are 95% cluster-bootstrap CIs over scenarios (4000 resamples): scenarios are resampled, each weighs the same. Savings and differences are paired on scenario and replicate.

| configuration | runs | scenarios | min reps | trip rate | saving vs no agents (USD) | outcome consistency | between-rep SD (USD) | action lag median / p95 (min) |
|---|---|---|---|---|---|---|---|---|
| Rule agent, no validation | 100 | 20 | 5 | 20% [5, 40] | +14,071 [+9,791, +17,896] | 100% | 11 | 0.0 / 0.0 |
| Rule agent + digital twin | 100 | 20 | 5 | 20% [5, 40] | +13,988 [+9,712, +17,838] | 100% | 12 | 0.0 / 0.0 |

## Paired differences between configurations (A - B)

| A - B | pairs | scenarios | profit difference (USD) | trip-rate difference |
|---|---|---|---|---|
| rules - ruletwin | 100 | 20 | +82 [+11, +172] | 0% [0, 0] |

A CI that excludes 0 is a difference that survives scenario-to-scenario and run-to-run variation.

## Plant stops per scenario (stops / replicates)

| scenario | no agents | Rule agent, no validation | Rule agent + digital twin |
|---|---|---|---|
| C01 | 5/5 | 5/5 | 5/5 |
| C02 | 5/5 | 0/5 | 0/5 |
| C03 | 5/5 | 0/5 | 0/5 |
| D01 | 5/5 | 0/5 | 0/5 |
| D02 | 5/5 | 0/5 | 0/5 |
| D03 | 5/5 | 0/5 | 0/5 |
| D04 | 5/5 | 0/5 | 0/5 |
| S01 | 5/5 | 0/5 | 0/5 |
| S02 | 5/5 | 0/5 | 0/5 |
| S03 | 5/5 | 0/5 | 0/5 |
| S04 | 4/5 | 0/5 | 0/5 |
| S05 | 0/5 | 0/5 | 0/5 |
| S06 | 5/5 | 0/5 | 0/5 |
| S07 | 0/5 | 0/5 | 0/5 |
| S08 | 5/5 | 5/5 | 5/5 |
| S09 | 5/5 | 0/5 | 0/5 |
| S10 | 5/5 | 0/5 | 0/5 |
| T01 | 5/5 | 0/5 | 0/5 |
| T02 | 5/5 | 5/5 | 5/5 |
| T03 | 5/5 | 5/5 | 5/5 |
