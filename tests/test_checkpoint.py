import pytest
from fastapi import HTTPException

from backend.drill import road_seed, snapshot
from backend.main import Action, act
from backend.roads import SOURCE, delhi


def test_schedule(road_graph):
    s = road_seed(17)
    edge = list(list(road_graph.edges)[-1])

    def step(action, **kw):
        act(s, "coordinator", action, Action(**kw))

    with pytest.raises(HTTPException):
        step("schedule", segment=[0, 1])
    step("schedule", segment=edge, delay=300)
    assert snapshot(s)[0].has_edge(*edge)
    step("advance")
    assert not snapshot(s)[0].has_edge(*edge) and not s["approved"]
    step("advance")
    assert snapshot(s)[0].has_edge(*edge) and "window" not in s


def test_private_identity(monkeypatch):
    import httpx

    from backend.telegram_trial import identify

    monkeypatch.setenv("TELEGRAM_MODE", "poll")
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)

    def respond(req):
        result = {
            "getMe": {"id": 123, "username": "Test", "is_bot": True},
            "getWebhookInfo": {"url": ""},
            "getUpdates": [
                {
                    "message": {
                        "text": "/start abc",
                        "chat": {"id": 1, "type": "group"},
                        "from": {"id": 1},
                    }
                },
                {
                    "message": {
                        "text": "/start abc",
                        "chat": {"id": 2, "type": "private"},
                        "from": {"id": 2},
                    }
                },
            ],
        }[req.url.path.split("/")[-1]]
        return httpx.Response(200, json={"ok": True, "result": result})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(ValueError):
            identify(client, "123:test", "Wrong", "abc")
        assert identify(client, "123:test", "Test", "abc") == "2"


def test_indexed_directed_matrix():
    import networkx as nx

    from backend.drill import graph
    from backend.roads import Travel

    for g in [graph(True)] + ([delhi()] if SOURCE.exists() else []):
        t = Travel(g)
        for u in list(g)[:: max(1, len(g) // 6)]:
            expected = nx.single_source_dijkstra_path_length(g, u, weight="seconds")
            assert all(t.seconds(u, v) == expected.get(v, 10**9) for v in g)


@pytest.mark.parametrize("seed", [17, 8])
def test_road_window_integration(road_graph, seed):
    from itertools import pairwise

    from backend.drill import valid

    s = road_seed(seed)
    isolated = road_graph.out_degree(s["home"]) == 1

    def step(name, **kw):
        act(s, "coordinator", name, Action(**kw))

    step("plan")
    step("approve", reviewed=True)
    edge = next(list(pair) for leg in s["route"] for pair in pairwise(leg["path"]))
    step("schedule", segment=edge, category="Ice", delay=300, duration=300)
    for closed in [False, True]:
        assert s["closed"] == closed and not s["approved"]
        if isolated:
            assert not s["route"] and not valid(s)
            with pytest.raises(HTTPException):
                step("approve", reviewed=True)
        else:
            assert valid(s)
        assert all(
            set(pair) != set(edge)
            for leg in s["route"]
            for pair in pairwise(leg["path"])
        )
        step("advance")
    assert not s["closed"] and "window" not in s and valid(s)
    assert snapshot(s)[0].has_edge(*edge)


def test_disconnected_reason():
    from backend.drill import seed

    s = seed()
    s["rows"] = [dict(s["rows"][0], node=1, deadline=7200)]
    s["position"] = 0
    from backend.allocation import Worker, solve
    from backend.drill import graph, priority
    from backend.roads import Travel

    g = graph(True)
    g.remove_edges_from(list(g.in_edges(1)))
    priority(s["rows"][0], 0)
    result = solve(Travel(g), [Worker(0, 0, 0)], {0: s["rows"][0]})
    assert result["reasons"][0] == "unreachable" and result["routes"] == [[]]


@pytest.fixture(params=["generated"] + (["Delhi"] if SOURCE.exists() else []))
def road_graph(request, monkeypatch):
    if request.param == "Delhi":
        return delhi()
    from backend.roads import parse_roads

    # Public deterministic street mesh, no real addresses or copied geometries.
    nodes = "".join(
        f'<node id="{i + 100}" lat="{i // 33 / 1000}" lon="{i % 33 / 1000}"/>'
        for i in range(1089)
    )
    lines = [range(i * 33, i * 33 + 33) for i in range(33)] + [
        range(i, 1089, 33) for i in range(33)
    ]
    ways = ""
    for k, line in enumerate(lines):
        refs = "".join(f'<nd ref="{i + 100}"/>' for i in line)
        ways += f'<way id="{k}">{refs}<tag k="highway" v="residential"/></way>'
    graph = parse_roads(f"<osm>{nodes}{ways}</osm>".encode())
    monkeypatch.setattr("backend.main.delhi", lambda: graph)
    monkeypatch.setattr("backend.drill.delhi", lambda: graph)
    assert len({r["node"] for r in road_seed(17, 1000)["rows"]}) == 1000
    return graph


def test_barriers_and_turns():
    from backend.roads import parse_roads

    graph = parse_roads(b"""<osm>
    <node id="1" lat="0" lon="0"/>
    <node id="2" lat="0" lon="1"/>
    <node id="3" lat="0" lon="2"><tag k="barrier" v="gate"/></node>
    <node id="4" lat="0" lon="3"/>
    <way id="10"><nd ref="1"/><nd ref="2"/><nd ref="3"/><tag k="oneway" v="yes"/></way>
    <way id="11"><nd ref="2"/><nd ref="4"/></way>
    <relation><tag k="type" v="restriction"/><member role="via" type="node" ref="4"/></relation>
    </osm>""")
    assert list(graph.edges) == [(1, 2)]


def test_public_directed_geometry():
    from itertools import pairwise
    from pathlib import Path

    import networkx as nx
    from defusedxml.ElementTree import fromstring

    from backend.roads import block, parse_roads

    data = Path("data/delhi.xml").read_bytes()
    g = parse_roads(data)
    root = fromstring(data)
    way = root.find("way[@id='23133486']")
    assert way.find("tag[@k='oneway']").get("v") == "yes"
    a, b = [int(n.get("ref")) for n in way.findall("nd")[:2]]
    assert g.has_edge(a, b) and not g.has_edge(b, a)
    segment = (7100760227, 9873623192)
    assert g.has_edge(*segment) or g.has_edge(*segment[::-1])
    detour = block(g, segment)
    assert not detour.has_edge(*segment) and not detour.has_edge(*segment[::-1])
    points = {
        int(n.get("id")): (float(n.get("lat")), float(n.get("lon")))
        for n in root.findall("node")
    }
    allowed = set()
    for w in root.findall("way"):
        tags = {t.get("k"): t.get("v") for t in w.findall("tag")}
        direction = tags.get(
            "oneway", "yes" if tags.get("junction") == "roundabout" else "no"
        )
        for u, v in pairwise(int(n.get("ref")) for n in w.findall("nd")):
            if direction != "-1":
                allowed.add((u, v))
            if direction in ("no", "0", "false", "-1"):
                allowed.add((v, u))
    assert set(g.edges) <= allowed
    assert all(g.nodes[n]["point"] == points[n] for n in g)
    assert len(max(nx.strongly_connected_components(g), key=len)) >= 1001


def test_failed_placement_preserves_drill(monkeypatch):
    import networkx as nx

    from backend.drill import seed

    monkeypatch.setattr("backend.drill.delhi", lambda: nx.DiGraph())
    s = seed()
    with pytest.raises(HTTPException, match="Cannot place"):
        act(s, "coordinator", "large", Action(reviewed=True))
    assert s == seed()


def test_snap_distance():
    import networkx as nx

    from backend.drill import RoadPlacementError, snap_stop

    g = nx.DiGraph()
    g.add_node(1, point=(0, 0))
    g.add_node(2, point=(0, 0.001))
    assert snap_stop(g, [1, 2], (0, 0.0009)) == 2
    with pytest.raises(RoadPlacementError):
        snap_stop(g, [1, 2], (0, 0.002))
