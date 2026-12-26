# Broker review and report

The broker accepts or rejects each finding, signs off, then opens the report.

## Behaviour

- Sign-off needs a decision on every finding. Any later change cancels it.
- The report opens only after sign-off, and contains accepted findings only.
- Each quote opens its source page. The saved public run links to the published PDF instead.
- Changes are saved one after another. A note is saved when you leave the field, and the click that
  follows it still counts.
- Text from documents and models is added to the page as text, never as HTML.

## Limits

- One user, no login. The app listens on localhost only, and refuses changes that another website asks
  for.
- Extracted text stays in a local SQLite file until the case is deleted.

## Code and tests

| Part | File |
| --- | --- |
| Decisions and sign-off | `cases/models/case.py` |
| Use cases | `cases/services/cases.py` |
| Routes | `cases/controllers/cases.py` |
| Components | `web/views/static/components/case-list.js`, `web/views/static/components/case-summary.js`, `web/views/static/components/top-findings.js`, `web/views/static/components/finding-filters.js`, `web/views/static/components/finding-card.js`, `web/views/static/components/source-pane.js`, `web/views/static/components/detail-lists.js` |
| Storage port | `cases/services/ports.py` |
| Report | `cases/views/report.py` |
| Storage | `cases/infrastructure/store.py` |
| Protection against other websites | `web/controllers/same_origin.py` |
| Start-up | `app.py` |
| Tests | `cases/tests/test_cases_api.py`, `web/tests/test_browser.py`, `web/tests/test_same_origin.py` |
