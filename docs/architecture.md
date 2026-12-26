# Architecture

The code in `src/covergap/` is split into apps. Each app has its own MVC layers and its own tests.

```
src/covergap/
  app.py            puts the parts together and starts the server
  helpers/          conversions and errors that every app may use
  analysis/         PDFs to checked facts and findings
    models/ services/ infrastructure/ tests/
  cases/            decisions, risk index, sign-off, report
    models/ services/ controllers/ views/ infrastructure/ samples/ tests/
  web/              the page
    controllers/ tests/
    views/
      templates/    base.html and the pages that extend it
      static/       app.js, components/, helpers/, locale/, styles.css
tests/              rules for the whole project: architecture, docs, dead code, demo
```

`cases` may use `analysis`. `web` uses neither: it talks to the API. All three may use `helpers`.

## Layers inside an app

```mermaid
flowchart LR
  C[controllers<br/>HTTP routes] --> S[services<br/>use cases]
  C --> V[views<br/>page, report]
  I[infrastructure<br/>model providers, PDF, SQLite] --> S
  S --> M[models<br/>data and rules]
  V --> M
  I --> M
```

An arrow means "imports". Nothing points outwards.

| Folder | MVC part | Holds |
| --- | --- | --- |
| `models/` | Model | Facts, findings, the case, the risk index |
| `services/` | Model | Use cases: analyse, check, review, sign off. Prompts and ports |
| `views/` | View | Templates, components and the Markdown report |
| `controllers/` | Controller | Routes, and errors turned into status codes |
| `infrastructure/` | | AvalAI and Claude clients, PDF reader, SQLite store, sample model |

## Ports

`services/ports.py` in each app says what its use cases need: a language model and a document reader
for `analysis`, a store for `cases`. `infrastructure/` provides them, and `app.py` connects the two.

To add another model provider, write a class with `name` and `structured()` in
`analysis/infrastructure/llm.py`, and choose it in `default_llm()` in the same file.

## Two deliberate exceptions

- Models use Pydantic, because the same types check the model's JSON and the API's.
- `analysis/services/analysis.py` uses LangGraph. The workflow is the use case, so hiding the library would add
  a layer without a benefit.

`tests/test_architecture.py` checks the folders, the import rules and the packages that each layer may
use.
