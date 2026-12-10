import json
from types import SimpleNamespace

from evalkit.judge import LLMJudge, calibrate, cohen_kappa


class FakeClient:
    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        v = self.verdicts.pop(0)
        msg = SimpleNamespace(content=json.dumps({"verdict": v, "reason": "test"}))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def test_kappa_perfect_and_chance():
    assert cohen_kappa([True, False, True], [True, False, True]) == 1.0
    assert abs(cohen_kappa([True, True, False, False], [True, False, True, False])) < 1e-9


def test_calibration_reports_disagreements():
    judge = LLMJudge(model="fake", client=FakeClient(["PASS", "FAIL", "PASS", "PASS"]))
    labelled = [{"question": "q", "answer": "a", "reference": "r", "human_pass": h} for h in (True, False, True, False)]
    res = calibrate(judge, labelled)
    assert res["agreement"] == 0.75 and len(res["disagreements"]) == 1
    assert res["disagreements"][0]["judge_pass"] is True


def test_unparseable_judge_output_fails_closed():
    client = FakeClient([])
    client.chat.completions.create = lambda **kw: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="I think it is fine"))])
    assert LLMJudge(model="fake", client=client)("q", "a", "r").passed is False
