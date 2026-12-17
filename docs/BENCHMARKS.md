# roads01 results
Modeled pending tasks only. Each grid row is the mean and range across seeds 17, 42, 91. Delhi uses seed 17 only. Identical directed travel costs within each scenario. Cache warming favors later methods. No real receipt or safety effect inferred.

|Graph|Tasks|Method|Scheduled|Unresolved priority 50+|Elapsed s|
|---|---|---|---|---|---|
|Grid|100|broadcast|0.000 (0.000 to 0.000)|30.667 (25.000 to 37.000)|0.000 (0.000 to 0.000)|
|Grid|100|fcfs|88.333 (85.000 to 91.000)|6.667 (5.000 to 9.000)|0.027 (0.020 to 0.033)|
|Grid|100|nearest|96.000 (96.000 to 96.000)|4.000 (4.000 to 4.000)|0.014 (0.012 to 0.015)|
|Grid|100|priority|94.000 (92.000 to 98.000)|0.000 (0.000 to 0.000)|0.021 (0.020 to 0.023)|
|Grid|100|solver|96.667 (96.000 to 98.000)|2.000 (0.000 to 4.000)|0.087 (0.070 to 0.117)|
|Grid|500|broadcast|0.000 (0.000 to 0.000)|150.000 (140.000 to 167.000)|0.000 (0.000 to 0.000)|
|Grid|500|fcfs|115.333 (113.000 to 119.000)|118.333 (107.000 to 133.000)|0.061 (0.057 to 0.064)|
|Grid|500|nearest|192.000 (192.000 to 192.000)|96.333 (90.000 to 108.000)|0.078 (0.076 to 0.080)|
|Grid|500|priority|181.667 (178.000 to 186.000)|38.000 (32.000 to 46.000)|0.115 (0.108 to 0.127)|
|Grid|500|solver|181.667 (178.000 to 186.000)|38.000 (32.000 to 46.000)|0.455 (0.408 to 0.481)|
|Grid|1000|broadcast|0.000 (0.000 to 0.000)|301.333 (296.000 to 307.000)|0.001 (0.000 to 0.001)|
|Grid|1000|fcfs|115.333 (113.000 to 119.000)|269.667 (265.000 to 273.000)|0.078 (0.068 to 0.086)|
|Grid|1000|nearest|192.000 (192.000 to 192.000)|249.667 (243.000 to 257.000)|0.162 (0.155 to 0.167)|
|Grid|1000|priority|178.667 (174.000 to 182.000)|131.333 (129.000 to 133.000)|0.256 (0.226 to 0.288)|
|Grid|1000|solver|178.667 (174.000 to 182.000)|131.333 (129.000 to 133.000)|1.074 (1.013 to 1.142)|
|Delhi|1000|broadcast|0.000 (0.000 to 0.000)|307.000 (307.000 to 307.000)|0.000 (0.000 to 0.000)|
|Delhi|1000|fcfs|112.000 (112.000 to 112.000)|273.000 (273.000 to 273.000)|4.399 (4.399 to 4.399)|
|Delhi|1000|nearest|192.000 (192.000 to 192.000)|251.000 (251.000 to 251.000)|4.638 (4.638 to 4.638)|
|Delhi|1000|priority|179.000 (179.000 to 179.000)|137.000 (137.000 to 137.000)|4.514 (4.514 to 4.514)|
|Delhi|1000|solver|179.000 (179.000 to 179.000)|137.000 (137.000 to 137.000)|3.111 (3.111 to 3.111)|

Penalty 0 across 9 residual schedules. Changes among shared jobs totaled 729 volunteer switches and 697 sequence changes. Missed urgent count 0.

Penalty 240 across 9 residual schedules. Changes among shared jobs totaled 472 volunteer switches and 477 sequence changes. Missed urgent count 0.

## Cold comparisons, 18 December
[360 validated runs and mixed churn](../evidence/cold35.md) supersede warm timings for method comparison. Historical tables retained.
