# Mumbai preparation / local Windows runs

mumbai03. Grid then Delhi, 12 workers, seeds 17/42/91. Means per three runs. Misses count all unscheduled tasks. High means score >=50. Matrix includes lazy forward row construction only. Peak is cumulative process working set in decimal MB. Timings include concurrent desktop activity.

|Road|N|Mode|Weighted|Urgent|Miss|High|Travel s|Elapsed min/median/max s|Matrix s|Peak MB|
|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
|Grid|100|broadcast|0.0|0.0|100.0|30.7|0.0|0.001/0.002/0.002|0.000|102|
|Grid|100|fcfs|2796.7|2.3|11.7|6.7|54480.0|0.009/0.010/0.010|0.002|102|
|Grid|100|nearest|3140.0|3.0|4.0|4.0|30660.0|0.008/0.008/0.008|0.003|102|
|Grid|100|priority|3213.3|3.0|6.0|0.0|42840.0|0.012/0.015/0.018|0.003|102|
|Grid|100|solver|3263.3|3.0|3.7|0.7|34080.0|0.063/0.071/0.078|0.003|102|
|Grid|500|broadcast|0.0|0.0|500.0|150.0|0.0|0.005/0.006/0.008|0.000|103|
|Grid|500|fcfs|3573.3|3.0|384.7|118.3|65640.0|0.024/0.025/0.035|0.004|103|
|Grid|500|nearest|5853.3|3.3|308.0|96.3|15420.0|0.036/0.036/0.037|0.002|103|
|Grid|500|priority|9370.0|11.0|318.3|38.0|48780.0|0.071/0.072/0.080|0.004|103|
|Grid|500|solver|9370.0|11.0|318.3|38.0|46980.0|0.433/0.459/0.508|0.006|103|
|Grid|1000|broadcast|0.0|0.0|1000.0|301.3|0.0|0.010/0.010/0.010|0.000|104|
|Grid|1000|fcfs|3573.3|3.0|884.7|269.7|65640.0|0.042/0.046/0.049|0.003|104|
|Grid|1000|nearest|5940.0|4.3|808.0|249.7|9480.0|0.078/0.080/0.086|0.001|104|
|Grid|1000|priority|12300.0|22.0|821.3|131.3|46560.0|0.132/0.159/0.239|0.005|104|
|Grid|1000|solver|12313.3|22.0|820.0|131.0|46620.0|0.675/0.985/1.150|0.007|104|
|Delhi|100|broadcast|0.0|0.0|100.0|30.7|0.0|0.021/0.022/0.026|0.007|192|
|Delhi|100|fcfs|2783.3|2.3|12.3|6.7|52826.3|0.960/0.976/1.136|0.570|192|
|Delhi|100|nearest|3340.0|3.0|1.3|0.3|29008.3|0.748/0.784/0.822|0.605|192|
|Delhi|100|priority|3353.3|3.0|1.3|0.0|36492.0|0.916/0.923/1.183|0.750|192|
|Delhi|100|solver|3363.3|3.0|1.0|0.0|29793.0|1.005/1.095/1.391|0.747|192|
|Delhi|500|broadcast|0.0|0.0|500.0|150.0|0.0|0.024/0.029/0.048|0.008|268|
|Delhi|500|fcfs|3560.0|3.3|385.3|118.3|64733.0|1.081/1.174/1.332|0.723|268|
|Delhi|500|nearest|5773.3|5.0|308.0|98.0|18570.0|1.221/1.285/1.320|1.109|268|
|Delhi|500|priority|9326.7|11.0|322.0|36.0|49895.0|1.376/1.393/1.693|1.134|268|
|Delhi|500|solver|9326.7|11.0|322.0|36.0|47830.3|3.858/4.073/4.346|3.054|268|
|Delhi|1000|broadcast|0.0|0.0|1000.0|301.3|0.0|0.029/0.029/0.032|0.006|360|
|Delhi|1000|fcfs|3613.3|3.7|884.7|269.3|64738.7|1.162/1.222/1.504|0.797|360|
|Delhi|1000|nearest|5840.0|3.7|808.0|247.0|12892.7|1.373/1.386/1.588|1.213|360|
|Delhi|1000|priority|11983.3|22.0|825.7|140.3|48772.0|1.527/1.535/1.588|1.086|360|
|Delhi|1000|solver|12056.7|22.0|822.3|141.3|47767.7|7.743/8.037/8.495|6.400|360|

## Dynamic replay

Order follows tests.measure. Grid first nine pairs, then Delhi. Changes count retained tasks only. Slot includes worker changes.

|Road|N|Seed|Penalty|Worker changes|Slot changes|Dropped|New|Weighted|Travel s|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Grid|100|17|0|43|59|0|2|2730|23400|
|Grid|100|17|240|43|59|0|2|2730|23400|
|Grid|100|42|0|50|56|1|2|2960|23220|
|Grid|100|42|240|61|64|0|1|3000|25020|
|Grid|100|91|0|62|68|3|2|2390|22050|
|Grid|100|91|240|55|55|2|2|2400|26190|
|Grid|500|17|0|59|85|22|21|8590|41670|
|Grid|500|17|240|59|77|16|15|8610|40950|
|Grid|500|42|0|129|129|32|32|8700|41490|
|Grid|500|42|240|113|129|28|27|8670|41310|
|Grid|500|91|0|89|114|9|7|8110|39240|
|Grid|500|91|240|73|83|18|17|8140|38340|
|Grid|1000|17|0|76|102|0|7|11270|38610|
|Grid|1000|17|240|58|70|2|9|11290|40230|
|Grid|1000|42|0|59|88|12|14|11580|36900|
|Grid|1000|42|240|118|128|28|33|11530|41220|
|Grid|1000|91|0|134|151|5|9|11220|42480|
|Grid|1000|91|240|134|151|5|9|11220|42480|
|Delhi|100|17|0|52|64|0|0|2890|26548|
|Delhi|100|17|240|52|64|0|0|2890|26548|
|Delhi|100|42|0|56|63|2|2|2990|25349|
|Delhi|100|42|240|54|58|2|3|3020|31679|
|Delhi|100|91|0|49|65|1|0|2490|21957|
|Delhi|100|91|240|49|65|1|0|2490|21957|
|Delhi|500|17|0|110|128|19|25|8760|44025|
|Delhi|500|17|240|110|128|19|25|8760|44025|
|Delhi|500|42|0|119|124|18|28|8140|45735|
|Delhi|500|42|240|119|124|18|28|8140|45735|
|Delhi|500|91|0|75|119|15|14|8490|42265|
|Delhi|500|91|240|119|131|29|30|8470|43916|
|Delhi|1000|17|0|103|129|23|30|11380|44926|
|Delhi|1000|17|240|103|129|23|30|11380|44926|
|Delhi|1000|42|0|121|139|8|14|11220|44071|
|Delhi|1000|42|240|121|139|8|14|11220|44071|
|Delhi|1000|91|0|113|122|26|39|11390|38598|
|Delhi|1000|91|240|113|122|26|39|11390|38598|

## Cold process sensitivity

mumbai02. Delhi seed 17. CP budget excludes candidate generation and validation.

|N|Method|Budget|Weighted|Travel s|Elapsed s|Matrix s|Peak MB|
|---|---|---:|---:|---:|---:|---:|---:|
|1000|priority|0|12150|48443|1.54|1.05|153.5|
|1000|solver|1|12150|47004|7.99|6.30|235.4|
|1000|solver|0.25|12150|47004|7.78|6.14|235.3|
|1000|priority|0|12150|48443|1.53|1.07|154.0|
|1000|solver|1|12150|47004|7.97|6.29|235.5|
|1000|solver|0.25|12150|47004|8.12|6.41|235.2|
|1000|priority|0|12150|48443|1.55|1.07|153.9|
|1000|solver|1|12150|47004|7.74|6.11|235.1|
|1000|solver|0.25|12150|47004|7.92|6.27|235.3|
|100|priority|0|3340|36183|0.82|0.59|145.6|
|100|solver|1|3340|28111|1.13|0.68|151.5|
|100|solver|0.25|3340|28111|1.10|0.63|150.9|
|500|priority|0|9600|49949|1.45|1.07|153.1|
|500|solver|1|9600|47501|4.48|3.31|189.0|
|500|solver|0.25|9600|47501|4.08|3.06|189.6|

## Guarded solver / 17 December

Run guard01, Windows Python, commit 9927da9. The full repeat retained all 90 static schedules and 36 dynamic replans with zero independent violations. The incumbent floor uses the same integer objective as greedy scoring. The urgent bonus exceeds the sum of all row scores. The point multiplier exceeds the sum of worker time horizons and maximum change penalties. Frozen stops are hard constraints. CP-SAT still searches a finite candidate set and may fall back.

The Delhi 1000 difference comes from seed 42. Against priority, the solver chose 13 additional 30-point tasks, two fewer 50-point tasks and one fewer 70-point task. Net weighted gain 220, ten extra tasks, three more unresolved at threshold 50, and 478 additional travel seconds. Both completed all 22 urgent tasks. Seeds 17 and 91 tied on weight and high-unresolved count. Preserving the original objective leaves the unfavorable threshold result visible. The slowest dynamic run was 25.416 s on Windows, seed 17 with penalty 240. It exceeds the 25 s API timeout and requires a separate worker or tighter compute controls.

Run limits02 used tests/container_trial.py via stdin in three fresh network-disabled amd64 containers, 1 GiB with swap disabled, 0.58 CPU and a 25 s process alarm. Delhi 1000, 12 workers, one-second CP selection. Elapsed times 18.455, 17.604 and 18.058 s. Peak resident memory 225560, 225996 and 226692 KiB. No urgent misses. Forward rows took 12.43 to 12.83 s. Timing includes Python module imports after the alarm and excludes container launch and AWS I/O. The CPU setting is a local test choice. No AWS performance guarantee.

## paired19 · retained baseline candidates

Run python -m tests.measure then python scripts/paired.py evidence/paired19.jsonl. Each cell shows penalty 0 / 240. The app default remains 120. All 126 schedules and replans passed independent validation. Local elapsed times include competing desktop test workloads and do not establish Lambda headroom.

Final selection already charges for changes to the worker and slot pair. Greedy ranking changed the available tours before selection. Retaining zero-penalty candidates alongside penalized ones keeps more choices while preserving frozen prefixes, validated fallback, objective floor and urgent then weighted precedence. A dropped visit is absent from the change cost. Lower switch counts among common tasks can therefore mask drops. Deterministic ranking and a single solver thread do not guarantee identical time-limited solutions.

Switches fell 2.1% in aggregate. Four improved, thirteen tied and Grid 100 seed 42 worsened by eleven while gaining 40 weight. Drops rose by three and travel by 12936 seconds. Grid 500 seed 91 alone lost nine extra tasks despite sixteen fewer switches. No consistent reduction. The prior Delhi threshold analysis remains applicable.

|Graph / size / seed|Switches|Slot changes|Dropped|Common|Weight|Travel s|
|---|---:|---:|---:|---:|---:|---:|
|Delhi 100 17|52 / 52|64 / 64|0 / 0|89 / 89|2890 / 2890|26548 / 26548|
|Delhi 100 42|56 / 54|63 / 58|2 / 2|83 / 83|2990 / 3020|25349 / 31679|
|Delhi 100 91|49 / 49|65 / 65|1 / 1|87 / 87|2490 / 2490|21957 / 21957|
|Delhi 500 17|110 / 110|128 / 128|19 / 19|147 / 147|8760 / 8760|44025 / 44025|
|Delhi 500 42|119 / 119|124 / 124|18 / 18|140 / 140|8140 / 8140|45735 / 45735|
|Delhi 500 91|75 / 75|119 / 109|15 / 15|159 / 159|8490 / 8490|42265 / 42931|
|Delhi 1000 17|103 / 103|129 / 129|23 / 23|144 / 144|11380 / 11380|44926 / 44926|
|Delhi 1000 42|121 / 121|139 / 139|8 / 8|156 / 156|11220 / 11220|44071 / 44071|
|Delhi 1000 91|113 / 113|122 / 122|26 / 26|140 / 140|11390 / 11390|38598 / 38598|
|Grid 100 17|43 / 43|59 / 59|0 / 0|83 / 83|2730 / 2730|23400 / 23400|
|Grid 100 42|50 / 61|56 / 64|1 / 0|84 / 85|2960 / 3000|23220 / 25020|
|Grid 100 91|62 / 55|68 / 55|3 / 2|83 / 84|2390 / 2400|22050 / 26190|
|Grid 500 17|59 / 59|85 / 77|22 / 16|144 / 150|8590 / 8610|41670 / 40950|
|Grid 500 42|129 / 129|129 / 129|32 / 32|142 / 142|8700 / 8700|41490 / 41490|
|Grid 500 91|89 / 73|114 / 83|9 / 18|160 / 151|8110 / 8140|39240 / 38340|
|Grid 1000 17|76 / 58|102 / 70|0 / 2|162 / 160|11270 / 11290|38610 / 40230|
|Grid 1000 42|59 / 59|88 / 88|12 / 12|158 / 158|11580 / 11580|36900 / 36900|
|Grid 1000 91|134 / 134|151 / 151|5 / 5|167 / 167|11220 / 11220|42480 / 42480|
|Total|1499 / 1467|1805 / 1714|196 / 199|2328 / 2325|135300 / 135450|642534 / 655470|

Longest replan in seconds 61.164

## jobs23 and delhi23

See [constrained runs](../evidence/jobs23.md). Separate twelve-worker solver trials and warm DynamoDB Local queue tests. No pooled timing or change to paired19 conclusions.
