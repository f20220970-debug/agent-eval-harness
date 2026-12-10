import json

import pytest

from evalkit.golden import GoldenSet
from evalkit.scorers import contains, exact, field_f1, numeric, token_f1


def write(tmp_path, rows):
    p = tmp_path / "set.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def test_version_changes_with_content(tmp_path):
    a = GoldenSet.load(write(tmp_path, [{"id": "1", "input": {}, "expected": {"answer": "x"}}]))
    b = GoldenSet.load(write(tmp_path, [{"id": "1", "input": {}, "expected": {"answer": "y"}}]))
    assert a.version != b.version


def test_duplicate_ids_rejected(tmp_path):
    rows = [{"id": "1", "input": {}, "expected": {}}] * 2
    with pytest.raises(ValueError, match="duplicate"):
        GoldenSet.load(write(tmp_path, rows))


def test_missing_field_rejected(tmp_path):
    with pytest.raises(ValueError, match="missing 'expected'"):
        GoldenSet.load(write(tmp_path, [{"id": "1", "input": {}}]))


def test_scorers():
    assert exact(" 30  Days", "30 days") == 1
    assert contains("The grace period is 30 days.", "30 days") == 1
    assert numeric("Rs. 3,000 per trip", 3000) == 1
    assert numeric("Rs. 3,500", 3000) == 0
    assert 0 < token_f1("thirty days grace", "grace period thirty days") < 1
    assert field_f1({"pan": "ABCPK1234Z", "name": "x"}, {"pan": "abcpk1234z", "name": "y"}) == 0.5
