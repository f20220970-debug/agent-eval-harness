"""Versioned golden sets.

A golden set is a JSONL file of cases. Its version is the hash of its
content, so a report always says exactly which cases it was scored on,
and two reports on different versions are never compared silently.
"""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Case:
    id: str
    input: dict
    expected: dict
    tags: tuple[str, ...] = ()


@dataclass
class GoldenSet:
    name: str
    cases: list[Case]
    version: str

    @classmethod
    def load(cls, path: str | Path) -> "GoldenSet":
        path = Path(path)
        raw = path.read_bytes()
        cases = []
        seen = set()
        for n, line in enumerate(raw.decode("utf-8").splitlines(), 1):
            if not line.strip():
                continue
            d = json.loads(line)
            for key in ("id", "input", "expected"):
                if key not in d:
                    raise ValueError(f"{path.name}:{n} missing '{key}'")
            if d["id"] in seen:
                raise ValueError(f"{path.name}:{n} duplicate id {d['id']}")
            seen.add(d["id"])
            cases.append(Case(d["id"], d["input"], d["expected"], tuple(d.get("tags", []))))
        return cls(path.stem, cases, hashlib.sha256(raw).hexdigest()[:12])

    def by_tag(self) -> dict[str, list[Case]]:
        out: dict[str, list[Case]] = {}
        for c in self.cases:
            for t in c.tags or ("untagged",):
                out.setdefault(t, []).append(c)
        return out
