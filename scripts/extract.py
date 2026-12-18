"""Derive a routing-only ODbL database from the public Overpass source."""

import hashlib
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from defusedxml.ElementTree import fromstring

raw = Path("feasibility-lab/evidence/stage2/roads/roads.osm").read_bytes()
assert (
    hashlib.sha256(raw).hexdigest()
    == "d6de092ba32cdb5c7aeaed659998cc03fa60ea04c5da51b08bdce9d87fdd5c1f"
)
root = fromstring(raw)
assert not root.findall("relation")
nodes = {n.get("id"): n for n in root.findall("node")}


def inside(n):
    return (
        28.62 < float(n.get("lat")) < 28.642 and 77.205 < float(n.get("lon")) < 77.231
    )


out = Element("osm", version="0.6")
SubElement(
    out, "note"
).text = "© OpenStreetMap contributors | https://www.openstreetmap.org/copyright | ODbL 1.0 | adapted 2026-12-08 snapshot"
used = set()
for w in root.findall("way"):
    refs = [r.get("ref") for r in w.findall("nd")]
    if all(inside(nodes[i]) for i in refs):
        used.update(refs)
        out.append(w)
for i in sorted(used):
    out.append(nodes[i])
for x in list(out)[1:]:
    for k in list(x.attrib):
        if k not in ("id", "lat", "lon"):
            del x.attrib[k]
    for t in x.findall("tag"):
        if (
            t.get("k")
            not in ["highway", "access", "vehicle", "motor_vehicle", "motorcar", "barrier", "junction", "oneway", "maxspeed"]
            and "conditional" not in t.get("k")
        ):
            x.remove(t)
data = tostring(out, encoding="utf-8")
Path("data/delhi.xml").write_bytes(data)
print(len(data), hashlib.sha256(data).hexdigest())
