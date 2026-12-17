"""Directed motor-road subset. No live traffic or turn relation coverage."""

import hashlib
import math
import os
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

import networkx as nx
from defusedxml.ElementTree import fromstring

DIGEST = "d6de092ba32cdb5c7aeaed659998cc03fa60ea04c5da51b08bdce9d87fdd5c1f"
SOURCE = Path(
    os.getenv("WARNINGLOOP_OSM", "feasibility-lab/evidence/stage2/roads/roads.osm")
)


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
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unverified Delhi snapshot")
    root = fromstring(data)
    points = {
        int(n.attrib["id"]): (float(n.attrib["lat"]), float(n.attrib["lon"]))
        for n in root.findall("node")
    }
    g = nx.DiGraph()
    for w in root.findall("way"):
        tags = {x.attrib["k"]: x.attrib["v"] for x in w.findall("tag")}
        if any(
            tags.get(k, "yes") not in ("yes", "public", "permissive", "designated")
            for k in ["access", "vehicle", "motor_vehicle", "motorcar"]
        ) or any("conditional" in k for k in tags):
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
        self.returns = {}

    def back(self, a, b):
        if b not in self.returns:
            self.returns[b] = nx.single_source_dijkstra_path_length(
                self.g.reverse(copy=False), b, weight="seconds"
            )
        return self.returns[b].get(a, 10**9)

    def seconds(self, a, b):
        if a not in self.cache:
            self.cache[a] = (
                nx.single_source_dijkstra_path_length(self.g, a, weight="seconds")
                if a in self.g
                else {}
            )
        return self.cache[a].get(b, 10**9)

    def path(self, a, b):
        return nx.shortest_path(self.g, a, b, weight="seconds")
