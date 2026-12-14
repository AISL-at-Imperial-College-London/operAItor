# Twin predictions per candidate: S09 / llmtwin (horizon 30 min)

Reconstructed by replaying the recorded run; 'T² (rec.)' is the value stored in the run record.
Fallback ranking: lower key wins (trip?, -trip time, targets not met, unsafe fraction, PCA).

| t (min) | candidate | recorded | predicted | trip at (min) | min to trip | targets not met | T² replay | T² rec. | applied |
|---|---|---|---|---|---|---|---|---|---|
| 12.0 | do nothing (counterfactual) | – | RUNNING | – | – | 2 | 2505.2679 | – |  |
| 12.0 | DR_LIC=24.0 | rejected | SAFE_TRIP | 35.9 | 23.9 | 2 | 3001.4809 | 3001.4809 |  |
| 12.0 | DR_LIC=26.0 | rejected | SAFE_TRIP | 39.5 | 27.5 | 2 | 3058.4242 | 3058.4242 |  |
| 12.0 | DR_LIC=29.0 | rejected | RUNNING | – | – | 2 | 2722.1234 | 2722.1234 |  |
| 12.0 | DR_LIC=29.5 | rejected | RUNNING | – | – | 2 | 2636.5157 | 2636.5157 |  |
| 17.5 | do nothing (counterfactual) | – | SAFE_TRIP | 46.2 | 28.7 | 2 | 3062.3392 | – |  |
| 17.5 | SET_THROUGHPUT=90 | rejected | SAFE_TRIP | 45.5 | 28.0 | 2 | 3036.7623 | 3036.7623 |  |
| 17.5 | SET_THROUGHPUT=80 | rejected | SAFE_TRIP | 44.4 | 26.9 | 2 | 2974.9147 | 2974.9147 |  |
| 17.5 | DR_LIC=25.0 | rejected | SAFE_TRIP | 41.6 | 24.1 | 2 | 3052.3036 | 3052.3036 |  |
| 23.0 | do nothing (counterfactual) | – | SAFE_TRIP | 46.2 | 23.2 | 2 | 3062.3392 | – |  |
| 23.0 | SET_THROUGHPUT=95.0 | rejected | SAFE_TRIP | 46.2 | 23.2 | 2 | 2997.5401 | 2997.5401 | **yes** |
| 23.0 | SET_THROUGHPUT=90.0 | rejected | SAFE_TRIP | 46.1 | 23.1 | 2 | 2948.3798 | 2948.3798 |  |
| 23.0 | SET_THROUGHPUT=70.0 | rejected | SAFE_TRIP | 44.9 | 21.9 | 2 | 2712.608 | 2712.608 |  |
| 23.0 | SET_THROUGHPUT=60.0 | rejected | SAFE_TRIP | 44.5 | 21.5 | 2 | 2621.3637 | 2621.3637 |  |
| 33.0 | do nothing (counterfactual) | – | SAFE_TRIP | 46.2 | 13.2 | 2 | 2997.5401 | – |  |
| 33.0 | TOP_TIC=335.0 | rejected | RUNNING | – | – | 2 | 4671.6377 | 4671.6377 | **yes** |
| 33.0 | TOP_TIC=332.5 | rejected | SAFE_TRIP | 50.0 | 17.0 | 2 | 3033.6621 | 3033.6621 |  |
| 33.0 | TOP_TIC=332.0 | rejected | SAFE_TRIP | 47.0 | 14.0 | 2 | 2913.2496 | 2913.2496 |  |
| 33.0 | NO_ACTION | rejected | SAFE_TRIP | 46.2 | 13.2 | 2 | 2997.5401 | 2997.5401 |  |
| 43.0 | do nothing (counterfactual) | – | SAFE_TRIP | 65.9 | 22.9 | 2 | 5015.9407 | – |  |
| 43.0 | NO_ACTION | rejected | SAFE_TRIP | 65.9 | 22.9 | 2 | 5015.9407 | 5015.9407 |  |
| 43.0 | TOP_TIC=330.0 | rejected | SAFE_TRIP | 51.5 | 8.5 | 2 | 3188.5627 | 3188.5627 |  |
| 43.0 | TOP_TIC=335.0 | rejected | SAFE_TRIP | 65.6 | 22.6 | 2 | 4812.0389 | 4812.0389 |  |
| 48.0 | do nothing (counterfactual) | – | SAFE_TRIP | 65.9 | 17.9 | 3 | 5015.9407 | – |  |
| 48.0 | TOP_TIC=334.5 | rejected | SAFE_TRIP | 63.6 | 15.6 | 3 | 4562.4165 | 4562.4165 |  |
| 48.0 | TOP_TIC=336.5 | rejected | SAFE_TRIP | 72.4 | 24.4 | 3 | 6265.3911 | 6265.3911 | **yes** |
| 48.0 | TOP_TIC=336.0 | rejected | SAFE_TRIP | 70.1 | 22.1 | 3 | 5925.9038 | 5925.9038 |  |
| 58.0 | do nothing (counterfactual) | – | RUNNING | – | – | 3 | 3131.811 | – |  |
| 58.0 | TOP_TIC=337.0; SET_THROUGHPUT=90.0 | rejected | RUNNING | – | – | 3 | 3817.6427 | 3817.6427 |  |
| 58.0 | TOP_TIC=336.0 | rejected | RUNNING | – | – | 3 | 2618.9105 | 2618.9105 | **yes** |
| 58.0 | TOP_TIC=337.0 | rejected | RUNNING | – | – | 3 | 3771.7919 | 3771.7919 |  |
| 58.0 | TOP_TIC=336.8 | rejected | RUNNING | – | – | 3 | 3510.7948 | 3510.7948 |  |
| 68.0 | do nothing (counterfactual) | – | RUNNING | – | – | 3 | 2395.0149 | – |  |
| 68.0 | TOP_TIC=335.0 | rejected | RUNNING | – | – | 3 | 1479.1318 | 1479.1318 | **yes** |
| 68.0 | TOP_TIC=335.5 | rejected | RUNNING | – | – | 3 | 1925.2136 | 1925.2136 |  |
| 68.0 | TOP_TIC=335.8; SET_THROUGHPUT=90.0 | rejected | RUNNING | – | – | 3 | 2189.5273 | 2189.5273 |  |
| 68.0 | TOP_TIC=335.6; SET_THROUGHPUT=92.0 | rejected | RUNNING | – | – | 3 | 2006.8282 | 2006.8282 |  |
| 78.0 | do nothing (counterfactual) | – | RUNNING | – | – | 3 | 1481.4191 | – |  |
| 78.0 | TOP_TIC=334.5 | rejected | RUNNING | – | – | 3 | 1087.4808 | 1087.4808 |  |
| 78.0 | TOP_TIC=334.0 | rejected | RUNNING | – | – | 3 | 797.0727 | 797.0727 | **yes** |
| 78.0 | SET_THROUGHPUT=90.0 | rejected | RUNNING | – | – | 3 | 1485.9939 | 1485.9939 |  |
| 88.0 | do nothing (counterfactual) | – | RUNNING | – | – | 3 | 963.8532 | – |  |
| 88.0 | TOP_TIC=333.5 | rejected | RUNNING | – | – | 3 | 668.2365 | 668.2365 |  |
| 88.0 | TOP_TIC=333.0 | rejected | RUNNING | – | – | 2 | 450.6815 | 450.6815 | **yes** |
| 88.0 | SET_THROUGHPUT=90.0; TOP_TIC=333.0 | rejected | RUNNING | – | – | 3 | 447.4957 | 447.4957 |  |
| 88.0 | SET_THROUGHPUT=85.0; TOP_TIC=333.5 | rejected | RUNNING | – | – | 3 | 663.4739 | 663.4739 |  |
| 98.0 | do nothing (counterfactual) | – | COMPLETED | – | – | 2 | 366.3066 | – |  |
| 98.0 | TOP_TIC=334.0 | rejected | COMPLETED | – | – | 3 | 736.8192 | 736.8192 |  |
| 98.0 | TOP_TIC=334.5 | rejected | COMPLETED | – | – | 3 | 997.6749 | 997.6749 |  |
| 98.0 | SET_THROUGHPUT=90.0 | rejected | COMPLETED | – | – | 2 | 357.7203 | 357.7203 |  |
| 103.0 | do nothing (counterfactual) | – | COMPLETED | – | – | 2 | 366.3066 | – |  |
| 103.0 | TOP_TIC=331.0 | rejected | COMPLETED | – | – | 2 | 181.6241 | 181.6241 | **yes** |
| 103.0 | SET_THROUGHPUT=92.0 | rejected | COMPLETED | – | – | 2 | 363.2131 | 363.2131 |  |
| 103.0 | SET_THROUGHPUT=93.0 | rejected | COMPLETED | – | – | 2 | 363.9563 | 363.9563 |  |
| 113.0 | do nothing (counterfactual) | – | COMPLETED | – | – | 2 | 181.6241 | – |  |
| 113.0 | BOT_TIC=355.0 | rejected | COMPLETED | – | – | 2 | 151.6317 | 151.6317 | **yes** |
| 113.0 | SET_THROUGHPUT=90.0 | rejected | COMPLETED | – | – | 2 | 189.2947 | 189.2947 |  |
| 113.0 | SET_THROUGHPUT=93.0 | rejected | COMPLETED | – | – | 2 | 185.3285 | 185.3285 |  |
