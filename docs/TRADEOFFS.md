# roads02 · Cold distance caches

Run with python -m tests.measure and redirect to a fresh file. This report reads evidence/roads02.jsonl. Times include candidate generation, travel and validation, with a fresh Travel per method. One process, fixed method order. Memory is the cumulative peak working set, not incremental per method. A deadline miss means a pending task with no scheduled on-time completion. All households begin unconfirmed. Broadcast models no outreach and no spontaneous receipts. These are synthetic schedules, never observed contact outcomes.

## Replanning totals over nine grid snapshots

|Cost per change|Shared|Dropped|Switches|Sequence changes|Urgent scheduled|Weighted|Misses|Unresolved 50+|Travel s|Runtime s|
|---|---|---|---|---|---|---|---|---|---|---|
|0|1144|120|729|697|91|66750|3424|504|319950|1.7796|
|240|1158|106|472|477|91|66860|3429|502|326970|1.7701|

Switches only count retained jobs. A job may change both position and volunteer. Frozen jobs cannot move. The 240 setting also changes candidate construction. The observed change cannot be attributed to CP-SAT alone. All 91 urgent jobs scheduled in both arms. Higher stability cost five visits and 7,020 seconds of modeled travel, while improving weighted coverage by 110 points. Runtime differences are too small to establish a speed advantage. Fixed synthetic grid links have seconds only.

## Static scenarios

Mean [range] over seeds 17, 42 and 91 for each row. All 90 schedules and 18 replans passed hard replay. Delhi instances use independent samples from a single strongly connected component. Separate closure and isolation checks. Grid times assume 90 seconds per edge. No traffic or turn-relation modeling. The solver selects among feasible tours with bounded search.

|Map|N|Method|Scheduled|High unresolved|Weighted|Travel s|Runtime s|
|---|---|---|---|---|---|---|---|
|Grid|100|broadcast|0.000 [0.000–0.000]|30.667 [25.000–37.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Grid|100|fcfs|88.333 [85.000–91.000]|6.667 [5.000–9.000]|2796.667 [2550.000–3230.000]|54480.000 [51840.000–57420.000]|0.013 [0.011–0.016]|
|Grid|100|nearest|96.000 [96.000–96.000]|4.000 [4.000–4.000]|3140.000 [2880.000–3440.000]|30660.000 [29700.000–32220.000]|0.010 [0.009–0.012]|
|Grid|100|priority|94.000 [92.000–98.000]|0.000 [0.000–0.000]|3213.333 [3100.000–3440.000]|42840.000 [41040.000–44640.000]|0.014 [0.012–0.016]|
|Grid|100|solver|96.667 [96.000–98.000]|2.000 [0.000–4.000]|3233.333 [3100.000–3500.000]|34680.000 [30780.000–41040.000]|0.036 [0.032–0.039]|
|Grid|500|broadcast|0.000 [0.000–0.000]|150.000 [140.000–167.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Grid|500|fcfs|115.333 [113.000–119.000]|118.333 [107.000–133.000]|3573.333 [3240.000–3750.000]|65640.000 [64980.000–66060.000]|0.024 [0.019–0.027]|
|Grid|500|nearest|192.000 [192.000–192.000]|96.333 [90.000–108.000]|5853.333 [5600.000–6100.000]|15420.000 [14220.000–16740.000]|0.029 [0.027–0.034]|
|Grid|500|priority|181.667 [178.000–186.000]|38.000 [32.000–46.000]|9370.000 [9090.000–9520.000]|48780.000 [48240.000–49140.000]|0.056 [0.054–0.058]|
|Grid|500|solver|181.667 [178.000–186.000]|38.000 [32.000–46.000]|9370.000 [9090.000–9520.000]|48780.000 [48240.000–49140.000]|0.198 [0.182–0.226]|
|Grid|1000|broadcast|0.000 [0.000–0.000]|301.333 [296.000–307.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Grid|1000|fcfs|115.333 [113.000–119.000]|269.667 [265.000–273.000]|3573.333 [3240.000–3750.000]|65640.000 [64980.000–66060.000]|0.028 [0.027–0.030]|
|Grid|1000|nearest|192.000 [192.000–192.000]|249.667 [243.000–257.000]|5940.000 [5620.000–6160.000]|9480.000 [8100.000–10620.000]|0.053 [0.052–0.054]|
|Grid|1000|priority|178.667 [174.000–182.000]|131.333 [129.000–133.000]|12300.000 [12080.000–12720.000]|46560.000 [46260.000–46980.000]|0.107 [0.104–0.110]|
|Grid|1000|solver|178.667 [174.000–182.000]|131.333 [129.000–133.000]|12300.000 [12080.000–12720.000]|46560.000 [46260.000–46980.000]|0.400 [0.383–0.431]|
|Delhi|100|broadcast|0.000 [0.000–0.000]|30.667 [25.000–37.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Delhi|100|fcfs|87.667 [85.000–90.000]|6.667 [5.000–8.000]|2783.333 [2520.000–3160.000]|52826.333 [52362.000–53725.000]|1.503 [1.414–1.552]|
|Delhi|100|nearest|98.667 [97.000–100.000]|0.333 [0.000–1.000]|3340.000 [3130.000–3550.000]|29008.333 [27642.000–30784.000]|1.567 [1.354–1.753]|
|Delhi|100|priority|98.667 [97.000–100.000]|0.000 [0.000–0.000]|3353.333 [3130.000–3590.000]|36492.000 [35950.000–37343.000]|1.563 [1.481–1.684]|
|Delhi|100|solver|98.667 [97.000–100.000]|0.000 [0.000–0.000]|3353.333 [3130.000–3590.000]|34242.667 [29435.000–37343.000]|1.637 [1.526–1.835]|
|Delhi|500|broadcast|0.000 [0.000–0.000]|150.000 [140.000–167.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Delhi|500|fcfs|114.667 [112.000–116.000]|118.333 [107.000–133.000]|3560.000 [3260.000–3800.000]|64733.000 [64304.000–65463.000]|1.772 [1.745–1.808]|
|Delhi|500|nearest|192.000 [192.000–192.000]|98.000 [91.000–111.000]|5773.333 [5640.000–5960.000]|18570.000 [17721.000–19419.000]|2.267 [2.218–2.297]|
|Delhi|500|priority|178.000 [170.000–186.000]|36.000 [29.000–44.000]|9326.667 [9060.000–9600.000]|49895.000 [46627.000–53109.000]|2.373 [2.296–2.428]|
|Delhi|500|solver|178.000 [170.000–186.000]|36.000 [29.000–44.000]|9326.667 [9060.000–9600.000]|49895.000 [46627.000–53109.000]|3.944 [3.878–3.980]|
|Delhi|1000|broadcast|0.000 [0.000–0.000]|301.333 [296.000–307.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|0.000 [0.000–0.000]|
|Delhi|1000|fcfs|115.333 [112.000–118.000]|269.333 [264.000–273.000]|3613.333 [3260.000–3960.000]|64738.667 [64304.000–65463.000]|1.948 [1.761–2.126]|
|Delhi|1000|nearest|192.000 [192.000–192.000]|247.000 [240.000–251.000]|5840.000 [5800.000–5880.000]|12892.667 [11903.000–13540.000]|2.558 [2.401–2.747]|
|Delhi|1000|priority|174.333 [166.000–179.000]|140.333 [130.000–154.000]|11983.333 [11720.000–12150.000]|48772.000 [46597.000–51276.000]|2.663 [2.428–3.091]|
|Delhi|1000|solver|174.333 [166.000–179.000]|140.333 [130.000–154.000]|11983.333 [11720.000–12150.000]|48772.000 [46597.000–51276.000]|5.019 [4.965–5.094]|

Process peak 331.6 MiB. Each road sample includes per-destination ID, path edge count and travel seconds. See raw file for worker schedules, dispersion, metres, elapsed times and urgent omissions.
