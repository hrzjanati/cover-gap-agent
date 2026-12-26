# Architecture

MVC, arranged in clean architecture layers. All code is in `src/covergap/`.

```mermaid
flowchart LR
  subgraph Outside
    C[controllers<br/>HTTP routes]
    V[views<br/>web page, report]
    I[infrastructure<br/>model providers, PDF, SQLite]
  end
  C --> S[services<br/>use cases]
  C --> V
  I --> S
  S --> M[models<br/>data and rules]
  V --> M
  I --> M
```

An arrow means "imports". Nothing points outwards.

| Folder | MVC part | Holds | May import |
| --- | --- | --- | --- |
| `models/` | Model | Facts, findings, the case, the risk index | Nothing else here |
| `services/` | Model | Use cases: analyse, check, review, sign off. Prompts and ports | `models` |
| `views/` | View | The page (`static/`) and the Markdown report | `models` |
| `controllers/` | Controller | Routes, and errors turned into status codes | `services`, `views`, `models` |
| `infrastructure/` | | AvalAI and Claude clients, PDF reader, SQLite store, sample model | `services`, `models` |
| `app.py` | | Puts the parts together and starts the server | Everything |

## Ports

`services/ports.py` says what the use cases need: a language model, a case store and a document
reader. `infrastructure/` provides them, and `app.py` connects the two. To add another model provider,
write a class with `name` and `structured()` in `infrastructure/llm.py`. Nothing else changes.

## Two deliberate exceptions

- Models use Pydantic, because the same types check the model's JSON and the API's.
- `services/analysis.py` uses LangGraph. The workflow is the use case, so hiding the library would add
  a layer without a benefit.

`tests/test_architecture.py` checks the import rules on every run.
