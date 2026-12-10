"""Per-case scorers. Each returns a float in [0, 1]."""
import re
from collections import Counter


def _norm(s) -> str:
    return " ".join(str(s).lower().split())


def exact(pred, expected) -> float:
    return float(_norm(pred) == _norm(expected))


def contains(pred, expected) -> float:
    return float(_norm(expected) in _norm(pred))


def numeric(pred, expected, tol: float = 0.01) -> float:
    nums = [float(n.replace(",", "")) for n in re.findall(r"-?\d[\d,]*\.?\d*", str(pred))]
    target = float(expected)
    return float(any(abs(n - target) <= tol * max(1.0, abs(target)) for n in nums))


def token_f1(pred, expected) -> float:
    p, g = _norm(pred).split(), _norm(expected).split()
    common = sum((Counter(p) & Counter(g)).values())
    if not common:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)


def field_f1(pred: dict, expected: dict) -> float:
    """F1 over key/value pairs, for structured extraction outputs."""
    pred = {k: _norm(v) for k, v in (pred or {}).items() if v is not None}
    gold = {k: _norm(v) for k, v in expected.items() if v is not None}
    tp = sum(1 for k, v in pred.items() if gold.get(k) == v)
    if not pred or not gold or not tp:
        return float(not pred and not gold)
    p, r = tp / len(pred), tp / len(gold)
    return 2 * p * r / (p + r)


SCORERS = {"exact": exact, "contains": contains, "numeric": numeric, "token_f1": token_f1, "field_f1": field_f1}
