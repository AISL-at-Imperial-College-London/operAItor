# Validators on one shared pool of proposals (R1.1)

Acceptance rate per ground-truth class: mean of per-scenario rates, 95% scenario-cluster bootstrap CI.

## Planner proposals

45 proposals from 8 scenarios; ground truth over the real plant: neutral 29, helpful 16.

| validator | accepts harmful (lower is better) | accepts helpful (higher is better) | accepts neutral |
|---|---|---|---|
| no validation | – (n=0) | 100% [100, 100] (n=16) | 100% [100, 100] (n=29) |
| LLM judge | – (n=0) | 14% [0, 43] (n=16) | 8% [0, 25] (n=29) |
| digital twin | – (n=0) | 57% [14, 86] (n=16) | 4% [0, 9] (n=29) |
| ADMIT T0–T3 | – (n=0) | 70% [43, 93] (n=16) | 64% [33, 92] (n=29) |
| ADMIT T0–T4 | – (n=0) | 70% [43, 93] (n=16) | 47% [17, 81] (n=29) |

Harmful proposals rejected by this validator alone (every other validator accepted): LLM judge 0, digital twin 0, ADMIT T0–T3 0, ADMIT T0–T4 0; accepted by every validator: 0

