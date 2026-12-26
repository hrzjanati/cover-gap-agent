# Risk index

Shows the broker where to look first.

## Behaviour

- Score: severity (1 to 3) times likelihood (1 to 3).
- Index: average of the three worst scores in an area, as a percentage of 9.
- Areas: people, goods, operations. Workforce findings are also grouped by job group.
- 60 or more is high caution, 30 or more is extra care.
- Unknown levels are counted but not scored. Rejected findings do not count.

## Limits

- Severity and likelihood are the model's estimates.
- The limits of 30 and 60 are a design choice, not a standard.
- It is not the probability of an accident or a claim.

## Code and tests

| Part | File |
| --- | --- |
| Calculation | `models/risk.py` |
| Charts | `views/static/app.js`, `views/static/styles.css` |
| Tests | `tests/test_risk.py` |
