# Document analysis

Turns a company's PDFs into checked facts and findings.

## Behaviour

- Accepts up to 6 text-based PDFs, 25 MB and 300 pages each. Encrypted files and scans are refused.
- Long documents are split into parts of about 40,000 characters. Eight are read at once.
- Steps: extract, verify, repair once, assess, second look at the workforce, validate.
- One analysis runs at a time. A second request gets status 409.
- Uses AvalAI if `AVALAI_API_KEY` is set, otherwise the Claude API. `COVERGAP_MODEL` changes the model.
- The fictional example uses hand-written output instead of a model.

## Limits

- No OCR. Pages without text are listed.
- Results vary between runs.
- The Claude path has not been run live.

## Code and tests

| Part | File |
| --- | --- |
| Workflow | `services/analysis.py` |
| Instructions to the model | `services/prompts.py` |
| Use case and lock | `services/cases.py` |
| What it needs from outside | `services/ports.py` |
| Data types | `models/schemas.py` |
| PDF reader | `infrastructure/pdf.py` |
| Model providers | `infrastructure/llm.py` |
| Hand-written sample | `infrastructure/stub.py` |
| Tests | `tests/test_agent.py`, `evals/run.py` |
