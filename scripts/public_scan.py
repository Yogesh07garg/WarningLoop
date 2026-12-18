"""Offline pattern inventory. Print paths and classifications only."""

import re
import subprocess
from collections import Counter

PATTERNS = {
    # Also flag renamed TIFFs and serialized polygon layers in history.
    "raster": rb"^(?:II[+*]\x00|MM\x00[+*])",
    "polygon": rb'"type"\s*:\s*"(?:Multi)?Polygon"',
    "provider": rb"(?:AKIA|ASIA)[A-Z0-9]{16}|\b[0-9]{6,12}:[\w-]{30,}|gh[pousr]_[\w]{30,}|github_pat_[\w]{40,}|xox[baprs]-[\w-]{20,}",
    "private-key": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "credential": rb"(?i)(?:password|api[_-]?key|secret_access_key|bearer|access_token|bot_token)\s*[:= ]\s*['\x22]?[\w/+=.-]{24,}",
    "personal-path": rb"(?i)[A-Z]:[\\/]+Users[\\/]+[^\\/\s]+[\\/]",
    "personal-mail": rb"(?i)[\w.+-]+@(?:gmail|outlook|yahoo|hotmail)\.[a-z]{2,}",
}
SENSITIVE = rb"(?i)(?:^|/)(?:\.env(?:\..*)?|credentials|.*\.(?:db|sqlite3?|pem|key|tfstate.*|tfvars.*|pbf|osm|tiff?|geojson|gpkg|mbtiles|shp|shx|dbf|vrt|jpe?g|png|webp|zip|gz|tfplan))$"


def git(*args):
    return subprocess.check_output(["git", *args])


def scan():
    current = set(git("ls-files", "-z").split(b"\0"))
    counts = Counter()
    findings = set()
    objects = git("rev-list", "--all", "--objects").splitlines()
    names = {}
    for line in objects:
        sha, _, path = line.partition(b" ")
        names[sha] = path
        if re.search(SENSITIVE, path):
            findings.add(("history", "sensitive-name", path))
    for path in current:
        if re.search(SENSITIVE, path):
            findings.add(("index", "sensitive-name", path))
    # Bound memory to a chunk of objects. No external scanner or upload.
    for offset in range(0, len(objects), 64):
        ids = [line.split()[0] for line in objects[offset : offset + 64]]
        data = subprocess.run(
            ["git", "cat-file", "--batch"],
            input=b"\n".join(ids) + b"\n",
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        pos = 0
        for sha in ids:
            end = data.index(b"\n", pos)
            oid, kind, length = data[pos:end].split()
            assert oid == sha
            counts[kind] += 1
            content = data[end + 1 : end + 1 + int(length)]
            pos = end + 2 + int(length)
            if kind == b"tree":
                continue
            for label, pattern in PATTERNS.items():
                if re.search(pattern, content):
                    findings.add(("history", label, names[sha] or kind))
    for path in current:
        if not path:
            continue
        with open(path.decode(), "rb") as file:
            data = file.read()
        for label, pattern in PATTERNS.items():
            if re.search(pattern, data):
                findings.add(("working", label, path))
    print(counts, "tracked", len(current) - 1)
    for area, label, name in sorted(findings):
        print(area, label, name.decode(errors="replace"))
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(scan())
