# Evidence checks

Plain code that stands between the model and the broker.

## Behaviour

- A quote must be on the page that the model named. Line breaks and quotation marks may differ, words
  may not.
- A finding needs a checked fact. If only a control implies the exposure, the finding says so.
- Cover is evidenced only if a cited policy passage names it. A general insurance statement makes it
  unclear.
- Employers' liability findings carry a note that the insurance is compulsory for most employers in
  Great Britain.

## Limits

- It proves that the words exist, not that the model understood them.

## Code and tests

| Part | File |
| --- | --- |
| Checks, ranking and unused workforce facts | `services/evidence.py` |
| Tests | `tests/test_agent.py` |
