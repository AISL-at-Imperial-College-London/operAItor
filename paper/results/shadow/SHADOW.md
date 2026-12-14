# Validators on one shared pool of proposals (R1.1)

Acceptance rate per ground-truth class: mean of per-scenario rates, 95% scenario-cluster bootstrap CI.

## Planner proposals

771 proposals from 20 scenarios; ground truth over the real plant: neutral 667, helpful 103, harmful 1.

| validator | accepts harmful (lower is better) | accepts helpful (higher is better) | accepts neutral |
|---|---|---|---|
| no validation | 100% [100, 100] (n=1) | 100% [100, 100] (n=103) | 100% [100, 100] (n=667) |
| LLM judge | 0% [0, 0] (n=1) | 85% [76, 93] (n=103) | 50% [45, 56] (n=667) |
| digital twin | 0% [0, 0] (n=1) | 27% [8, 48] (n=103) | 0% [0, 0] (n=667) |
| ADMIT T0–T3 | 0% [0, 0] (n=1) | 47% [33, 61] (n=103) | 36% [27, 46] (n=667) |
| ADMIT T0–T4 | 0% [0, 0] (n=1) | 30% [18, 45] (n=103) | 23% [16, 31] (n=667) |

Harmful proposals rejected by this validator alone (every other validator accepted): LLM judge 0, digital twin 0, ADMIT T0–T3 0, ADMIT T0–T4 0; accepted by every validator: 0

