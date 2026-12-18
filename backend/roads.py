"""Directed motor-road subset. No live traffic or turn relation coverage."""

import hashlib
import math
import os
import time
from array import array
from functools import lru_cache
from heapq import heappop, heappush
from itertools import pairwise
from pathlib import Path

import networkx as nx
from defusedxml.ElementTree import fromstring

DIGEST = "d6de092ba32cdb5c7aeaed659998cc03fa60ea04c5da51b08bdce9d87fdd5c1f"
SOURCE = Path(os.getenv("WARNINGLOOP_OSM", "data/delhi.xml"))


def metres(a, b):
    y, x = map(math.radians, a)
    v, u = map(math.radians, b)
    return 12742000 * math.asin(
        math.sqrt(
            math.sin((y - v) / 2) ** 2
            + math.cos(y) * math.cos(v) * math.sin((x - u) / 2) ** 2
        )
    )


@lru_cache(maxsize=1)
def delhi():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() not in (
        DIGEST,
        "4bbf5d1710978f9d70d7110552812279374174dcfcf8270effd40663a25e78df",
    ):
        raise ValueError("Unverified Delhi snapshot")
    return parse_roads(data)


def restricted(tags):
    return any(
        tags.get(k, "yes") not in ("yes", "public", "permissive", "designated")
        for k in ("access", "vehicle", "motor_vehicle", "motorcar")
    ) or any("conditional" in k for k in tags)


def parse_roads(data):
    root = fromstring(data)
    # No access credentials in a drill. Never route through a gate or restricted node.
    excluded = set()
    for node in root.findall("node"):
        tags = {t.attrib["k"]: t.attrib["v"] for t in node.findall("tag")}
        if tags.get("barrier", "no") != "no" or restricted(tags):
            excluded.add(int(node.attrib["id"]))
    # Without turn-state routing, close the entire via junction conservatively.
    blocked_ways: set[int] = set()
    for relation in root.findall("relation"):
        if not any(
            t.get("k") == "type" and t.get("v", "").startswith("restriction")
            for t in relation.findall("tag")
        ):
            continue
        via = [m for m in relation.findall("member") if m.get("role") == "via"]
        if not via:
            raise ValueError("Restriction without via")
        for member in via:
            if member.get("type") not in ("node", "way"):
                raise ValueError("Unsupported restriction")
            target = excluded if member.get("type") == "node" else blocked_ways
            target.add(int(member.attrib["ref"]))
    points = {
        int(n.attrib["id"]): (float(n.attrib["lat"]), float(n.attrib["lon"]))
        for n in root.findall("node")
    }
    g = nx.DiGraph()
    for w in root.findall("way"):
        tags = {x.attrib["k"]: x.attrib["v"] for x in w.findall("tag")}
        if restricted(tags) or int(w.attrib["id"]) in blocked_ways:
            continue
        nodes = [int(n.attrib["ref"]) for n in w.findall("nd")]
        direction = tags.get(
            "oneway",
            "yes"
            if tags.get("junction") == "roundabout" or tags.get("highway") == "motorway"
            else "no",
        )
        if direction == "-1":
            nodes.reverse()
        if direction not in ("-1", "yes", "true", "1", "no", "false", "0"):
            continue
        speed = tags.get("maxspeed", "")
        kph = min(20, int(speed)) if speed.isdecimal() and int(speed) > 0 else 20
        for a, b in pairwise(nodes):
            if a in excluded or b in excluded:
                continue
            distance = metres(points[a], points[b])
            for u, v in (
                [(a, b), (b, a)] if direction in ("no", "false", "0") else [(a, b)]
            ):
                seconds = max(1, math.ceil(distance * 3.6 / kph))
                if not g.has_edge(u, v) or seconds < g[u][v]["seconds"]:
                    g.add_edge(
                        u,
                        v,
                        seconds=seconds,
                        meters=round(distance, 2),
                        edge=f"{w.attrib['id']}/{u}/{v}",
                        oneway=direction not in ("no", "false", "0"),
                        access=tags.get("access", "unspecified"),
                    )
    nx.set_node_attributes(g, {n: points[n] for n in g}, "point")
    return nx.freeze(g)


def snap(g, point, limit=100):
    distance, node = min((metres(point, d["point"]), n) for n, d in g.nodes(data=True))
    return node if distance <= limit else None


def block(g, segment):
    if not segment:
        return g
    a, b = segment
    copy = nx.DiGraph(g)
    copy.remove_edges_from([(a, b), (b, a)])
    return copy


class Travel:
    def __init__(self, g):
        self.g = g
        self.cache = {}
        self.index = dict(zip(g, range(len(g))))
        self.matrix_s = 0.0
        self.adj = [
            [(self.index[v], data["seconds"]) for v, data in g[u].items()] for u in g
        ]
        self.returns = {}

    def back(self, a, b):
        if b not in self.returns:
            self.returns[b] = nx.single_source_dijkstra_path_length(
                self.g.reverse(copy=False), b, weight="seconds"
            )
        return self.returns[b].get(a, 10**9)

    def seconds(self, a, b):
        if a not in self.cache:
            start = time.perf_counter()
            # Indexed adjacency avoids repeated NetworkX attribute lookups.
            row = [10**9] * len(self.index)
            if a in self.index:
                source = self.index[a]
                row[source] = 0
                heap = [(0, source)]
                while heap:
                    cost, u = heappop(heap)
                    if row[u] != cost:
                        continue
                    for v, seconds in self.adj[u]:
                        candidate = cost + seconds
                        if candidate < row[v]:
                            row[v] = candidate
                            heappush(heap, (candidate, v))
            self.cache[a] = array("Q", row)
            self.matrix_s += time.perf_counter() - start
        return self.cache[a][self.index[b]] if b in self.index else 10**9

    def path(self, a, b):
        return nx.shortest_path(self.g, a, b, weight="seconds")
