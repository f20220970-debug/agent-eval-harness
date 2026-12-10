import json

from evalkit.cli import main
from evalkit.gate import check
from evalkit.golden import GoldenSet
from evalkit.runner import run_suite


def report(acc, tags, version="v1"):
    return {"golden_version": version, "accuracy": acc, "by_tag": tags}


def test_gate_passes_small_drop():
    assert check(report(0.90, {"a": 0.9}), report(0.91, {"a": 0.9})).passed


def test_gate_fails_large_drop():
    res = check(report(0.85, {"a": 0.85}), report(0.90, {"a": 0.90}))
    assert not res.passed and "FAIL" in res.lines[0]


def test_gate_fails_on_one_tag_even_if_overall_holds():
    res = check(report(0.90, {"a": 1.0, "b": 0.80}), report(0.90, {"a": 0.9, "b": 0.90}))
    assert not res.passed


def test_gate_refuses_different_golden_versions():
    assert not check(report(0.9, {}, "v2"), report(0.9, {}, "v1")).passed


def test_runner_survives_crashing_agent(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps({"id": str(i), "input": {"x": i}, "expected": {"answer": str(i)}}) for i in range(4)))

    def agent(inp):
        if inp["x"] == 2:
            raise RuntimeError("boom")
        return str(inp["x"])

    rep = run_suite(GoldenSet.load(p), agent, "exact")
    assert rep.accuracy == 0.75
    assert rep.results[2].error.startswith("RuntimeError")


def test_cli_run_against_committed_baseline(capsys):
    assert main(["run", "suites.yaml", "--out", "runs"]) == 0
    assert "ok" in capsys.readouterr().out
