# Agent evaluation harness

One test runner for every agent: versioned golden sets, per-case scoring, an LLM judge that is checked against human labels before it is trusted, and a CI gate that blocks a merge when accuracy drops.

## Why

Prompt and model changes break agents quietly. A tweak that fixes one question can break five others. This harness runs every golden set on every change and compares the result with the last release, so a drop shows up in the pull request and not in production.

## Pieces

- **Golden sets** (`evalkit/golden.py`). JSONL cases with `id`, `input`, `expected` and `tags`. The version is a hash of the file, so every report names the exact cases it was scored on. Duplicate IDs and missing fields are rejected on load.
- **Scorers** (`evalkit/scorers.py`). `exact`, `contains`, `numeric` with tolerance, `token_f1` for free text, and `field_f1` for structured extraction.
- **LLM judge** (`evalkit/judge.py`). A rubric-based PASS/FAIL judge for answers where wording varies. `calibrate()` runs the judge over human-labelled cases and reports agreement, Cohen's kappa and every disagreement, so the rubric can be fixed before the judge is used for gating. Unparseable judge output counts as FAIL.
- **Runner** (`evalkit/runner.py`). Runs an agent over a golden set and records the score, latency and output per case. A crashing case scores 0 and the suite carries on. Reports break accuracy down by tag and include p95 latency.
- **Gate** (`evalkit/gate.py`). Compares a new report with the baseline. It fails on a drop of more than 2 points overall or 5 points on any tag, and refuses to compare reports scored on different golden-set versions.

## Usage

```bash
pip install -r requirements.txt
python -m evalkit.cli run suites.yaml              # run all suites, gate against baselines
python -m evalkit.cli promote runs/<report>.json   # make a report the new baseline
python -m evalkit.cli gate runs/new.json baselines/claims_faq.json
```

`suites.yaml` lists the suites:

```yaml
suites:
  - name: claims FAQ demo
    golden: examples/claims_faq.jsonl
    agent: examples.faq_agent:answer      # any function: input dict -> output
    scorer: contains                      # or exact, numeric, token_f1, field_f1, judge
    max_drop: 2.0
```

`examples/adapters.py` wraps the four agents from my other projects (text-to-SQL, policy RAG, document extraction and the Hinglish voice agent) as plain functions, so each gets a suite.

## Demo

The demo FAQ agent answers by keyword lookup. It scores 75% on its 12-case golden set because it misses paraphrased questions, such as "approve treatment at a network hospital without payment". The per-tag report shows exactly where.

## CI

`.github/workflows/eval-gate.yml` runs the tests and then every suite on each push and pull request. The job fails when a suite falls past its allowance, and the reports are uploaded as an artifact.

## Tests

```bash
pytest -q
```
