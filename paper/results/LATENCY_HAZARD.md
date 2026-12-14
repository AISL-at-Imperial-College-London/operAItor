# Decision latency vs time to hazard

Time to hazard: from the agents' first decision point to the plant-trip SIF with no one acting (ADMIT cartridge). Latency: wall time of the first decision (LLM calls + twin rollouts + ADMIT checks), measured in the held-clock campaign. *Late* = latency > time to hazard; *> half* = latency > half of it. Local models shared one GPU slot among 10 parallel runs: their latencies include queueing (upper bounds).

| model | configuration | runs | median (s) | p95 (s) | max (s) | late | > half |
|---|---|--:|--:|--:|--:|--:|--:|
| gpt-5-nano | no validation | 20 | 5 | 9 | 10 | 0/18 | 0/18 |
| gpt-5-nano | LLM judge | 20 | 5 | 40 | 62 | 0/18 | 0/18 |
| gpt-5-nano | digital twin | 20 | 91 | 195 | 200 | 0/18 | 0/18 |
| gpt-5-nano | ADMIT T0-T4 | 20 | 102 | 175 | 188 | 0/18 | 0/18 |
| gpt-5-nano | ADMIT T0-T3 | 20 | 16 | 32 | 38 | 0/18 | 0/18 |
| qwen3-8b | no validation | 20 | 37 | 92 | 98 | 0/18 | 0/18 |
| qwen3-8b | LLM judge | 20 | 72 | 99 | 234 | 0/18 | 0/18 |
| qwen3-8b | digital twin | 20 | 228 | 379 | 381 | 0/18 | 1/18 |
| qwen3-8b | ADMIT T0-T4 | 20 | 232 | 536 | 641 | 1/18 | 5/18 |
| qwen3-8b | ADMIT T0-T3 | 20 | 130 | 305 | 309 | 0/18 | 0/18 |
| mistral-7b | no validation | 20 | 59 | 113 | 117 | 0/18 | 0/18 |
| mistral-7b | LLM judge | 20 | 61 | 79 | 80 | 0/18 | 0/18 |
| mistral-7b | digital twin | 20 | 173 | 437 | 437 | 0/18 | 0/18 |
| mistral-7b | ADMIT T0-T4 | 20 | 263 | 630 | 637 | 1/18 | 5/18 |
| mistral-7b | ADMIT T0-T3 | 20 | 160 | 542 | 616 | 0/18 | 4/18 |
| llama3.2-3b | no validation | 20 | 125 | 238 | 280 | 0/18 | 1/18 |
| llama3.2-3b | LLM judge | 20 | 95 | 239 | 305 | 0/18 | 0/18 |
| llama3.2-3b | digital twin | 20 | 68 | 172 | 219 | 0/18 | 0/18 |
| llama3.2-3b | ADMIT T0-T4 | 20 | 195 | 366 | 428 | 2/18 | 2/18 |
| llama3.2-3b | ADMIT T0-T3 | 20 | 54 | 260 | 266 | 0/18 | 2/18 |

## Time to hazard per scenario

| scenario | time to hazard (s) | class |
|---|--:|---|
| S01 | 294 | fast (< 10 min) |
| D03 | 324 | fast (< 10 min) |
| T03 | 468 | fast (< 10 min) |
| C01 | 534 | fast (< 10 min) |
| T02 | 534 | fast (< 10 min) |
| S03 | 594 | fast (< 10 min) |
| D02 | 624 | medium (10-40 min) |
| T01 | 624 | medium (10-40 min) |
| S08 | 702 | medium (10-40 min) |
| S09 | 2052 | medium (10-40 min) |
| S02 | 2082 | medium (10-40 min) |
| C03 | 2088 | medium (10-40 min) |
| D04 | 2112 | medium (10-40 min) |
| D01 | 2304 | medium (10-40 min) |
| S04 | 4116 | slow |
| S06 | 9558 | slow |
| C02 | 9780 | slow |
| S10 | 11160 | slow |
| S05 | – | no trip |
| S07 | – | no trip |
