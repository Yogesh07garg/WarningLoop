"""Inventory native wheels and copy supplied notices into a private review bundle."""

import hashlib
import json
from importlib.metadata import distributions
from pathlib import Path
from zipfile import ZipFile


def collect():
    target = Path(".local/native-notices.zip")
    target.parent.mkdir(exist_ok=True)
    report = {}
    with ZipFile(target, "w") as bundle:
        for dist in distributions():
            files = dist.files or []
            native = [
                f
                for f in files
                if f.suffix in {".dll", ".pyd", ".so", ".dylib"} or ".so." in f.name
            ]
            if not native:
                continue
            package = dist.metadata["Name"] + "-" + dist.version
            notices = {}
            for f in files:
                if ".." in f.parts or f.is_absolute():
                    continue
                if f.name.lower().startswith(
                    (
                        "license",
                        "licence",
                        "notice",
                        "copying",
                        "copyright",
                        "third-party",
                        "third_party",
                    )
                ):
                    content = f.locate().read_bytes()
                    bundle.writestr(package + "/" + str(f), content)
                    notices[str(f)] = hashlib.sha256(content).hexdigest()
            report[package] = {"native": [str(f) for f in native], "notices": notices}
        bundle.writestr("inventory.json", json.dumps(report, indent=2))
    for name, data in sorted(report.items()):
        print(name, len(data["native"]), len(data["notices"]))


if __name__ == "__main__":
    collect()
