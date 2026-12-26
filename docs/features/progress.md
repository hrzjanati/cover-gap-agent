# Progress

Shows the stage, the percentage and the time left while an analysis runs.

## Behaviour

- The page asks for progress once a second, also after a reload.
- The percentage never goes back and stops at 99 until the result is saved.
- Once eight parts are read, the estimate uses their real speed.

## Limits

- Time left is an estimate. One slow part can hold it up.

## Code and tests

| Part | File |
| --- | --- |
| Estimate | `services/progress.py` |
| Display | `views/static/app.js` |
| Tests | `tests/test_progress.py` |
