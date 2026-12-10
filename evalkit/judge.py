"""LLM-as-judge, and calibration of the judge against human labels.

A judge is only trusted after it agrees with people. calibrate() reports
raw agreement and Cohen's kappa on a set of human-labelled cases, plus
the cases where judge and human disagree, so the rubric can be fixed.
"""
import json
import os
import re
from dataclasses import dataclass

RUBRIC = """You grade one answer from an insurance support assistant.

Question: {question}
Reference answer: {reference}
Assistant answer: {answer}

Mark PASS only if the assistant answer states the same facts as the reference,
with the same numbers, and adds nothing that contradicts it. Wording may differ.
Mark FAIL if a number differs, a fact is missing, or the answer refuses when
the reference has an answer.

Return JSON: {{"verdict": "PASS" or "FAIL", "reason": "one sentence"}}"""


@dataclass
class Verdict:
    passed: bool
    reason: str


class LLMJudge:
    def __init__(self, model: str | None = None, client=None, rubric: str = RUBRIC):
        if client is None:
            from openai import OpenAI
            client = OpenAI(base_url=os.getenv("OPENAI_BASE_URL"), api_key=os.getenv("OPENAI_API_KEY", "ollama"))
        self.client, self.rubric = client, rubric
        self.model = model or os.getenv("JUDGE_MODEL", "gpt-4o-mini")

    def __call__(self, question: str, answer: str, reference: str) -> Verdict:
        resp = self.client.chat.completions.create(
            model=self.model, temperature=0, response_format={"type": "json_object"},
            messages=[{"role": "user", "content": self.rubric.format(question=question, reference=reference, answer=answer)}])
        text = resp.choices[0].message.content or ""
        try:
            d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
            return Verdict(str(d.get("verdict", "")).upper() == "PASS", str(d.get("reason", "")))
        except (AttributeError, json.JSONDecodeError):
            return Verdict(False, f"unparseable judge output: {text[:80]}")


def cohen_kappa(a: list[bool], b: list[bool]) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def calibrate(judge, labelled: list[dict]) -> dict:
    """labelled: [{"question", "answer", "reference", "human_pass": bool}]"""
    judge_votes, human_votes, disagreements = [], [], []
    for item in labelled:
        v = judge(item["question"], item["answer"], item["reference"])
        judge_votes.append(v.passed)
        human_votes.append(bool(item["human_pass"]))
        if v.passed != item["human_pass"]:
            disagreements.append({**item, "judge_pass": v.passed, "judge_reason": v.reason})
    n = len(labelled)
    return {"n": n,
            "agreement": round(sum(j == h for j, h in zip(judge_votes, human_votes)) / n, 3) if n else 0.0,
            "kappa": round(cohen_kappa(judge_votes, human_votes), 3),
            "disagreements": disagreements}
