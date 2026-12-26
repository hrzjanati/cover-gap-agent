# Document analysis

Turns a company's PDFs into checked facts and findings.

## Behaviour

- Accepts up to 6 text-based PDFs, 25 MB and 300 pages each. Encrypted files, damaged files
  and scans are refused with a reason.
- Long documents are split into parts of about 40,000 characters. Eight are read at once.
- Steps: extract, verify, repair once, assess, second look at the workforce, validate.
- One analysis runs at a time. A second request gets status 409.
- Uses AvalAI if `AVALAI_API_KEY` is set, otherwise the Claude API. `COVERGAP_MODEL` changes the model.
- The fictional example uses hand-written output instead of a model. It goes through the same steps, so
  it also waits for a running analysis.

## Limits

- No OCR. Pages without text are listed.
- Results vary between runs.
- The Claude path has not been run live.

## Code and tests

| Part | File |
| --- | --- |
| Workflow | `analysis/services/analysis.py` |
| Instructions to the model | `analysis/services/prompts.py` |
| Use case and lock | `cases/services/cases.py` |
| What it needs from outside | `analysis/services/ports.py` |
| Data types | `analysis/models/schemas.py` |
| PDF reader | `analysis/infrastructure/pdf.py` |
| Model providers | `analysis/infrastructure/llm.py` |
| Hand-written sample | `analysis/infrastructure/stub.py` |
| Upload | `web/views/static/components/upload-form.js`, `web/views/static/components/file-drop.js`, `web/views/static/helpers/files.js` |
| Tests | `analysis/tests/test_agent.py`, `evals/run.py` |
