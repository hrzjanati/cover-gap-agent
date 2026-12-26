# Evidence checks

Plain code that stands between the model and the broker.

## Behaviour

- A quote must be on the page that the model named. Line breaks, quotation marks and hyphens inside
  words may differ, words and numbers may not. Whole words and
  numbers only: "insured" does not match "uninsured", and "5" does not match "15".
- A finding needs a checked fact. If only a control implies the exposure, the finding says so.
- Cover is evidenced only if a cited policy passage names it. A general insurance statement makes it
  unclear.
- Employers' liability findings carry a note that the insurance is compulsory for most employers in
  Great Britain.

## Limits

- A quote is refused if it cuts off a raised footnote number after a year or amount. The model gets one
  chance to repair it.
- "250" is accepted on a page that writes "1 250" with a space.
- It proves that the words exist, not that the model understood them.

## Code and tests

| Part | File |
| --- | --- |
| Checks, ranking and unused workforce facts | `analysis/services/evidence.py` |
| Comparing text | `helpers/text.py` |
| Tests | `analysis/tests/test_agent.py`, `helpers/tests/test_text.py` |
