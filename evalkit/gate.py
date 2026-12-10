"""Regression gate: compare a new report with the last released one.

Fails when overall accuracy drops by more than the allowed points, or
when any tag drops by more than the per-tag allowance. Refuses to compare
reports scored on different golden-set versions.
"""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GateResult:
    passed: bool
    lines: list[str]


def check(new: dict, baseline: dict, max_drop_points: float = 2.0, max_tag_drop_points: float = 5.0) -> GateResult:
    lines = []
    if new["golden_version"] != baseline["golden_version"]:
        return GateResult(False, [f"golden set changed ({baseline['golden_version']} -> {new['golden_version']}); "
                                  "re-run the baseline on the new set before comparing"])
    drop = 100 * (baseline["accuracy"] - new["accuracy"])
    ok = drop <= max_drop_points
    lines.append(f"overall {100 * baseline['accuracy']:.1f}% -> {100 * new['accuracy']:.1f}% "
                 f"({-drop:+.1f} pts) {'ok' if ok else 'FAIL'}")
    for tag, old in baseline["by_tag"].items():
        cur = new["by_tag"].get(tag)
        if cur is None:
            continue
        d = 100 * (old - cur)
        tag_ok = d <= max_tag_drop_points
        ok &= tag_ok
        if not tag_ok or abs(d) >= 1:
            lines.append(f"  {tag}: {100 * old:.1f}% -> {100 * cur:.1f}% ({-d:+.1f} pts) {'ok' if tag_ok else 'FAIL'}")
    return GateResult(ok, lines)


def load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
