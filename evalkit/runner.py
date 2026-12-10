"""Runs an agent over a golden set and scores every case."""
import importlib
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .golden import GoldenSet
from .scorers import SCORERS


@dataclass
class CaseResult:
    id: str
    tags: tuple[str, ...]
    score: float
    latency_ms: float
    output: object
    error: str | None = None


@dataclass
class Report:
    suite: str
    golden_version: str
    agent: str
    created: str
    results: list[CaseResult] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return sum(r.score for r in self.results) / len(self.results) if self.results else 0.0

    def by_tag(self) -> dict[str, float]:
        groups: dict[str, list[float]] = {}
        for r in self.results:
            for t in r.tags or ("untagged",):
                groups.setdefault(t, []).append(r.score)
        return {t: sum(s) / len(s) for t, s in sorted(groups.items())}

    def p95_latency_ms(self) -> float:
        lat = sorted(r.latency_ms for r in self.results)
        return lat[min(len(lat) - 1, int(0.95 * len(lat)))] if lat else 0.0

    def to_json(self) -> dict:
        return {"suite": self.suite, "golden_version": self.golden_version, "agent": self.agent,
                "created": self.created, "accuracy": round(self.accuracy, 4), "by_tag": self.by_tag(),
                "p95_latency_ms": round(self.p95_latency_ms(), 1),
                "results": [asdict(r) for r in self.results]}

    def save(self, folder: str | Path) -> Path:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{self.suite}_{self.created.replace(':', '').replace('-', '')[:15]}.json"
        path.write_text(json.dumps(self.to_json(), indent=2, default=str), encoding="utf-8")
        return path


def load_agent(spec: str) -> Callable[[dict], object]:
    """'package.module:function' -> callable taking a case input dict."""
    mod, _, fn = spec.partition(":")
    return getattr(importlib.import_module(mod), fn)


def run_suite(golden: GoldenSet, agent: Callable[[dict], object], scorer: str | Callable, agent_name: str = "agent",
              judge=None) -> Report:
    score_fn = SCORERS[scorer] if isinstance(scorer, str) and scorer != "judge" else scorer
    report = Report(golden.name, golden.version, agent_name, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    for case in golden.cases:
        t = time.perf_counter()
        try:
            out = agent(case.input)
            err = None
        except Exception as e:  # one failing case must not stop the suite
            out, err = None, f"{type(e).__name__}: {e}"
        ms = 1000 * (time.perf_counter() - t)
        if err:
            s = 0.0
        elif scorer == "judge":
            s = float(judge(case.input.get("question", ""), str(out), str(case.expected["answer"])).passed)
        else:
            s = score_fn(out, case.expected["answer"])
        report.results.append(CaseResult(case.id, case.tags, s, ms, out, err))
    return report
