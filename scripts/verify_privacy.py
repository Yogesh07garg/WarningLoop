"""Read-only check of a separately authorized, private, single-branch candidate."""

import json
import re
import subprocess
import sys
from pathlib import Path

ADDRESS = b"179332552+Yogesh07garg@users.noreply.github.com"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def files(repo, commit):
    result = {}
    for line in git(repo, "ls-tree", "-rz", commit).split(b"\0"):
        if line:
            info, path = line.split(b"\t", 1)
            mode, kind, oid = info.split()
            assert kind == b"blob"
            result[path] = mode, oid.decode()
    return result


def verify(candidate):
    if not __debug__:
        raise RuntimeError("Assertions required")
    plan = json.loads(Path("evidence/private/redactions54.json").read_text("utf-8-sig"))
    (identity,) = plan["identities"]
    old, other = re.findall(rb"<([^>]+)>", identity.encode())
    assert old == other and old != ADDRESS
    allowed = {
        oid: (path.encode(), prefix.encode(), count)
        for oid, path, prefix, count in plan["blobs"]
    }
    assert len(allowed) == len(plan["blobs"]) == 17
    assert git(candidate, "for-each-ref", "--format=%(refname)").splitlines() == [
        b"refs/heads/main"
    ]
    mapping = {}
    checked = set()
    histories = [
        git(repo, "rev-list", "--reverse", "--topo-order", "main").decode().splitlines()
        for repo in (".", candidate)
    ]
    for before, after in zip(*histories, strict=True):
        a = git(".", "cat-file", "commit", before)
        b = git(candidate, "cat-file", "commit", after)
        header, message = a.split(b"\n\n", 1)
        expected = []
        for line in header.splitlines():
            field, value = line.split(b" ", 1)
            if field == b"tree":
                value = b.splitlines()[0].removeprefix(b"tree ")
            elif field == b"parent":
                value = mapping[value.decode()].encode()
            else:
                assert field in (b"author", b"committer")
                assert value.count(b"<" + old + b">") == 1
                value = value.replace(b"<" + old + b">", b"<" + ADDRESS + b">")
            expected.append(field + b" " + value)
        assert b == b"\n".join(expected) + b"\n\n" + message
        left, right = files(".", before), files(candidate, after)
        assert left.keys() == right.keys()
        for path, (mode, oid) in left.items():
            new_mode, new_oid = right[path]
            assert mode == new_mode
            if oid not in allowed:
                assert oid == new_oid
                continue
            name, prefix, count = allowed[oid]
            assert name == path
            if (oid, new_oid) not in checked:
                data = git(".", "cat-file", "blob", oid)
                assert data.count(prefix) == count
                assert git(candidate, "cat-file", "blob", new_oid) == data.replace(
                    prefix, b"%USERPROFILE%"
                )
                checked.add((oid, new_oid))
        mapping[before] = after
    assert {oid for oid, _ in checked} == set(allowed)
    assert len(set(mapping.values())) == len(mapping) == len(histories[0])
    print(json.dumps(mapping, indent=2))


if __name__ == "__main__":
    verify(sys.argv[1])
