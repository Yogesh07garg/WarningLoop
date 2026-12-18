# Roads52 · 18 December 2026 · F06

[Bundled ODbL extract](../data/README.md), 4,425 raw points and 977 ways. After exclusions 4,310 nodes, 7,441 directed arcs, 3,736 nodes in the largest strongly connected component. test_public_directed_geometry checks every retained endpoint and permitted direction against XML, including one-way 23133486 and blocked segment 7100760227–9873623192. test_barriers_and_turns exercises conservative exclusion with a generated relation. No real turn relations in this source. No invented links. Distances use road coordinates, posted speed capped at 20 km/h or estimated 20 when missing. Synthetic stops use a designated connected access node checked within 100 m of the rounded location. No private address geocoding. Out-of-range, disconnected, denied approval, reopening and unchanged state on placement failure covered by tests/test_checkpoint.py. Public53 injected placement failure was visible in Edge before successful grid reset.

[Raw independent run](roads52.jsonl) on Windows Python 3.12. In the activated environment run the following from root. No historical observations replaced.

~~~powershell
python -c "from tests.measure import measure,delhi; [measure(delhi(),n,17,True,('nearest','priority','solver'),dynamic=False) for n in (100,500,1000)]"
~~~

All nine schedules passed validation. All destinations reachable from the selected depot, with sample paths replayed against Dijkstra distances. High-priority misses in nearest / priority / solver order were 0/0/0, 103/33/33, 250/117/117. One seed, 12 synthetic workers, one second CP limit. No claim of general advantage. Historical 360 runs remain on the earlier graph. SAM52 exercised the real interactive route, closure and handoff, see integration53.md.
