"""Read-only SACHET preview. Never initiates outreach."""

import hashlib
import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from xml.etree.ElementTree import ParseError

import httpx
from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring
from shapely.geometry import Point, Polygon

from .roads import metres

BASE = "https://sachet.ndma.gov.in/cap_public_website/"
FEED = BASE + "rss/rss_india.xml"
CAP = BASE + "FetchXMLFile?identifier="
NS = "{urn:oasis:names:tc:emergency:cap:1.2}"
LOCK = Lock()
CACHE = Path(".local/network.json")


def instant(value):
    d = datetime.fromisoformat(value)
    if d.tzinfo is None:
        raise ValueError("Timezone missing")
    return d.astimezone(UTC)


def point(value):
    lat, lon = map(float, value.split(","))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinate range")
    return lat, lon


def parse(raw, source):
    if len(raw) > 2_000_000:
        raise ValueError("Oversize CAP")
    try:
        root = fromstring(raw, forbid_dtd=True)
    except (DefusedXmlException, ParseError) as exc:
        raise ValueError("Invalid CAP XML") from exc
    if root.tag != NS + "alert":
        raise ValueError("Expected CAP 1.2")

    def field(n, k):
        return (n.findtext(NS + k) or "").strip()

    a = {
        k: field(root, k)
        for k in ["identifier", "sender", "sent", "status", "msgType", "scope"]
    }
    if (
        not all(a.values())
        or a["scope"] != "Public"
        or a["msgType"] not in ("Alert", "Update", "Cancel")
    ):
        raise ValueError("Unsupported alert")
    sent = instant(a["sent"])
    refs = []
    for ref in field(root, "references").split():
        sender, identifier, stamp = ref.split(",")
        if not sender or not identifier or instant(stamp) >= sent:
            raise ValueError("Reference time")
        refs.append([sender, identifier, instant(stamp).isoformat()])
    if a["msgType"] == "Alert" and refs:
        raise ValueError("Initial alert cannot replace revisions")
    if a["msgType"] != "Alert" and not refs:
        raise ValueError("Missing references")
    variants = []
    for info in root.findall(NS + "info"):
        v = {
            k: field(info, k)
            for k in [
                "language",
                "event",
                "severity",
                "urgency",
                "certainty",
                "effective",
                "onset",
                "expires",
                "description",
                "instruction",
                "headline",
            ]
        }
        for k in ["effective", "onset", "expires"]:
            if v[k]:
                instant(v[k])
        if v["expires"] and instant(v["expires"]) <= instant(
            v["effective"] or a["sent"]
        ):
            raise ValueError("Invalid validity window")
        if not v["event"] or not v["severity"]:
            raise ValueError("Incomplete info")
        areas = []
        for area in info.findall(NS + "area"):
            polygons = []
            for el in area.findall(NS + "polygon"):
                coords = [point(pair) for pair in (el.text or "").split()]
                if (
                    len(coords) < 4
                    or coords[0] != coords[-1]
                    or not Polygon(coords).is_valid
                ):
                    raise ValueError("Invalid polygon")
                polygons.append(coords)
            circles = []
            for el in area.findall(NS + "circle"):
                center, radius = (el.text or "").split()
                if not 0 <= float(radius) <= 40075:
                    raise ValueError("Invalid radius")
                circles.append((point(center), float(radius)))
            areas.append(
                {
                    "name": field(area, "areaDesc"),
                    "polygons": polygons,
                    "circles": circles,
                    "geocodes": [
                        [field(code, "valueName"), field(code, "value")]
                        for code in area.findall(NS + "geocode")
                        if field(code, "valueName") and field(code, "value")
                    ],
                }
            )
        variants.append({**v, "areas": areas})
    if not variants and a["msgType"] != "Cancel":
        raise ValueError("Missing info")
    return {
        **a,
        "refs": refs,
        "info": variants,
        "source": source,
        "digest": hashlib.sha256(raw).hexdigest(),
        "key": [a["sender"], a["identifier"], sent.isoformat()],
    }


def targets(info, location, verified_codes=()):
    """Exact namespace/value matches only. Never infer codes from place names."""
    if any(
        tuple(code) in verified_codes
        for area in info["areas"]
        for code in area.get("geocodes", [])
    ):
        return True
    if location is None:
        return False
    return any(
        any(Polygon(p).covers(Point(location)) for p in a["polygons"])
        or any(metres(center, location) <= km * 1000 for center, km in a["circles"])
        for a in info["areas"]
    )


def lifecycle(records, now):
    unique: dict[tuple, dict] = {}
    for a in records:
        k = tuple(a["key"])
        if k in unique and unique[k]["digest"] != a["digest"]:
            raise ValueError("Conflicting revision")
        unique[k] = a
    replaced = {
        tuple(ref)
        for a in unique.values()
        if a["status"] == "Actual" and instant(a["sent"]) <= now
        for ref in a["refs"]
    }
    unknown = set()
    cancelled = set()
    for k, a in sorted(unique.items(), key=lambda pair: instant(pair[1]["sent"])):
        parents = [tuple(ref) for ref in a["refs"]]
        if any(
            ref not in unique or ref in unknown or unique[ref]["status"] != a["status"]
            for ref in parents
        ):
            unknown.add(k)
        if any(
            ref in cancelled or (ref in unique and unique[ref]["msgType"] == "Cancel")
            for ref in parents
        ):
            cancelled.add(k)
    # A missing intermediate may link a cancellation to a still-visible root.
    # Do not guess which of the sender's earlier warnings it replaces.
    unresolved = {
        ref[0]
        for k in unknown
        if unique[k]["status"] == "Actual" and instant(unique[k]["sent"]) <= now
        for ref in unique[k]["refs"]
    }
    # Competing siblings are ambiguous until a single successor references both.
    roots: dict[tuple, set] = {}
    leaves: dict[tuple, set] = {}
    for k, a in sorted(unique.items(), key=lambda pair: instant(pair[1]["sent"])):
        if a["status"] != "Actual" or instant(a["sent"]) > now or k in unknown:
            continue
        roots[k] = set().union(*(roots[tuple(ref)] for ref in a["refs"])) or {k}
        if k not in replaced:
            for root in roots[k]:
                leaves.setdefault(root, set()).add(k)
    ambiguous = {key for group in leaves.values() if len(group) > 1 for key in group}
    result = []
    for k, a in unique.items():
        if a["status"] != "Actual":
            state = "Non-operational"
        elif instant(a["sent"]) > now:
            state = "Future"
        elif k in replaced:
            state = "Superseded"
        elif k in unknown:
            state = "Unknown reference"
        elif a["msgType"] == "Cancel":
            state = "Cancellation"
        elif k in cancelled:
            state = "Cancelled chain"
        elif k in ambiguous or k[0] in unresolved:
            state = "Revision under review"
        elif any(not i["expires"] for i in a["info"]):
            state = "Unknown expiry"
        elif any(instant(i["expires"]) <= now for i in a["info"]):
            state = "Expired or mixed validity"
        elif any(instant(i["effective"] or a["sent"]) > now for i in a["info"]):
            state = "Pending"
        else:
            state = "Within validity"
        result.append({**a, "state": state})
    return result


def fetch(client, url, cache):
    # Do not immediately retry a rate-limited request or override Retry-After.
    try:
        return fetch_once(client, url, cache)
    except httpx.HTTPStatusError as exc:
        if (
            exc.response.status_code not in (502, 503, 504)
            or "retry-after" in exc.response.headers
        ):
            raise
    except (httpx.ConnectError, httpx.TimeoutException):
        time.sleep(0.25)
        return fetch_once(client, url, cache)
    time.sleep(0.25)
    return fetch_once(client, url, cache)


def fetch_once(client, url, cache):
    old = cache.get(url, {})
    headers = {}
    if old.get("etag"):
        headers["If-None-Match"] = old["etag"]
    if old.get("modified"):
        headers["If-Modified-Since"] = old["modified"]
    with client.stream("GET", url, headers=headers) as r:
        if r.status_code == 304 and old:
            return bytes.fromhex(old["raw"]), 304
        r.raise_for_status()
        data = bytearray()
        for chunk in r.iter_bytes(65536):
            data.extend(chunk)
            if len(data) > 2_000_000:
                raise ValueError("Response too large")
        cache[url] = {
            "raw": data.hex(),
            "etag": r.headers.get("etag"),
            "modified": r.headers.get("last-modified"),
        }
        return bytes(data), r.status_code


def activation_records(data):
    if data["stale"]:
        return []
    return [
        {**item, "verified_sample": item["digest"] == data.get("verified")}
        for item in data["history"]
    ]


def refresh():
    with LOCK:
        stored = (
            json.loads(CACHE.read_text())
            if CACHE.exists()
            else {"history": [], "cache": {}}
        )
        previous = stored.get("attempt")
        result = refresh_snapshot(stored)
        if stored.get("attempt") != previous:
            CACHE.parent.mkdir(exist_ok=True)
            tmp = CACHE.with_suffix(".tmp")
            tmp.write_text(json.dumps(stored))
            tmp.replace(CACHE)
        return result


def ancestors(client, item, stored):
    """Only fetch fixed-origin numeric identifiers. Never follow CAP-supplied URLs."""
    known = {tuple(a["key"]) for a in stored["history"]}
    pending = list(item["refs"])
    found = []
    attempts = 0
    while pending and attempts < 2:
        ref = pending.pop(0)
        if tuple(ref) in known or not re.fullmatch(r"[0-9]{8,22}", ref[1]):
            continue
        attempts += 1
        url = CAP + ref[1]
        try:
            raw, code = fetch_once(client, url, {})
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                continue
            raise
        stored["responses"].append(code)
        parent = parse(raw, url)
        if parent["key"] != ref or parent["status"] != item["status"]:
            continue
        found.append(parent)
        known.add(tuple(ref))
        pending.extend(parent["refs"])
    return found


def refresh_snapshot(stored, *, transport=None):
    if time.time() - stored.get("attempt", 0) > 300 and time.time() >= stored.get(
        "retryAt", 0
    ):
        stored.update(
            attempt=time.time(),
            stale=True,
            status="Unavailable",
            responses=[],
            verified=None,
        )
        try:
            with httpx.Client(
                timeout=4,
                transport=transport,
                trust_env=False,
                headers={"User-Agent": "WarningLoop/1.0 student research"},
            ) as client:
                feed, code = fetch(client, FEED, stored["cache"])
                stored["responses"].append(code)
                ids = list(
                    dict.fromkeys(
                        re.findall(
                            re.escape(CAP) + r"(\d{8,22})(?!\d)",
                            feed.decode("utf8"),
                        )
                    )
                )
                if not ids:
                    raise ValueError("No CAP links")
                cursor = stored.get("cursor", 0) % len(ids)
                url = CAP + ids[cursor]
                stored["cursor"] = (cursor + 1) % len(ids)
                raw, code = fetch(client, url, stored["cache"])
                stored["responses"].append(code)
                item = parse(raw, url)
                # Retain the sampled revision even if ancestor lookup fails.
                history = lifecycle([*stored["history"], item], datetime.now(UTC))
                if len(history) > 256:
                    raise ValueError("Revision store full")
                stored["history"] = history
                parents = ancestors(client, item, stored)
                history = lifecycle([*history, *parents], datetime.now(UTC))
                if len(history) > 256:
                    raise ValueError("Revision store full")
                stored.update(
                    history=history,
                    status=f"Sampled CAP {cursor + 1} of {len(ids)} links",
                    verified=item["digest"],
                    stale=False,
                    checked=time.time(),
                )
                stored["cache"] = {
                    k: v for k, v in stored["cache"].items() if k in (FEED, url)
                }
        except (httpx.HTTPError, ParseError, ValueError) as e:
            if isinstance(e, httpx.HTTPStatusError):
                delay = e.response.headers.get("retry-after", "").strip()
                if delay.isascii() and delay.isdigit() and len(delay) <= 10:
                    stored["retryAt"] = time.time() + int(delay)
            stored["status"] = "Unavailable · " + type(e).__name__
    return {
        **{k: v for k, v in stored.items() if k not in ("cache", "history")},
        "history": lifecycle(stored["history"], datetime.now(UTC)),
    }


if __name__ == "__main__":
    data = refresh()
    print({k: v for k, v in data.items() if k != "history"})
    for item in data["history"]:
        print(
            item["sent"],
            item["state"],
            item["digest"],
            [i["event"] for i in item["info"]],
        )
