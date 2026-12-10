"""Command line entry points.

    python -m evalkit.cli run suites.yaml            run every suite, save reports
    python -m evalkit.cli gate runs/new.json baselines/x.json
    python -m evalkit.cli promote runs/new.json      make a report the new baseline
"""
import argparse
import shutil
import sys
from pathlib import Path

import yaml

from . import gate
from .golden import GoldenSet
from .runner import load_agent, run_suite


def cmd_run(args) -> int:
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    judge = None
    status = 0
    for suite in cfg["suites"]:
        golden = GoldenSet.load(suite["golden"])
        if suite["scorer"] == "judge" and judge is None:
            from .judge import LLMJudge
            judge = LLMJudge()
        report = run_suite(golden, load_agent(suite["agent"]), suite["scorer"], suite["agent"], judge)
        path = report.save(args.out)
        print(f"{suite['name']}: {100 * report.accuracy:.1f}% on {len(golden.cases)} cases "
              f"(golden {golden.version}, p95 {report.p95_latency_ms():.0f} ms) -> {path}")
        base = Path(cfg.get("baselines", "baselines")) / f"{golden.name}.json"
        if base.exists():
            res = gate.check(report.to_json(), gate.load(base), suite.get("max_drop", 2.0))
            print("\n".join(res.lines))
            status |= 0 if res.passed else 1
        else:
            print(f"  no baseline at {base}; run 'promote' to create one")
    return status


def cmd_gate(args) -> int:
    res = gate.check(gate.load(args.new), gate.load(args.baseline), args.max_drop)
    print("\n".join(res.lines))
    return 0 if res.passed else 1


def cmd_promote(args) -> int:
    report = gate.load(args.report)
    dest = Path(args.baselines) / f"{report['suite']}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(args.report, dest)
    print(f"baseline for {report['suite']} is now {args.report}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="evalkit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("config"); r.add_argument("--out", default="runs"); r.set_defaults(fn=cmd_run)
    g = sub.add_parser("gate"); g.add_argument("new"); g.add_argument("baseline")
    g.add_argument("--max-drop", type=float, default=2.0); g.set_defaults(fn=cmd_gate)
    p = sub.add_parser("promote"); p.add_argument("report"); p.add_argument("--baselines", default="baselines")
    p.set_defaults(fn=cmd_promote)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
