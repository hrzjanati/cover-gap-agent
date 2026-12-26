# Broker review and report

The broker accepts or rejects each finding, signs off, then opens the report.

## Behaviour

- Sign-off needs a decision on every finding. Any later change cancels it.
- The report opens only after sign-off, and contains accepted findings only.
- Each quote opens its source page. The saved public run links to the published PDF instead.
- Text from documents and models is added to the page as text, never as HTML.

## Limits

- One user, no login. The app listens on localhost only.
- Extracted text stays in a local SQLite file until the case is deleted.

## Code and tests

| Part | File |
| --- | --- |
| Decisions and sign-off | `models/case.py` |
| Use cases | `services/cases.py` |
| Routes | `controllers/cases.py` |
| Page | `views/static/index.html`, `views/static/app.js`, `views/static/styles.css` |
| Report | `views/report.py` |
| Storage | `infrastructure/store.py` |
| Start-up | `app.py` |
| Tests | `tests/test_app.py` |
