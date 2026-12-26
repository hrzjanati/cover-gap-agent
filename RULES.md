# Project rules

These rules apply to everyone who changes this project, people and coding agents alike. A change that
breaks one is not finished.

## 1. Read before you write

Before writing any code, read:

1. this file
2. [docs/README.md](docs/README.md), then [docs/architecture.md](docs/architecture.md)
3. the page in [docs/features/](docs/features/) for the feature you are changing

If a page and the code disagree, find out which is right and fix the other in the same change.

## 2. Every feature has a page

- One Markdown file for each feature, in `docs/features/`. Start from
  [the template](docs/features/_template.md).
- Write or update the page **before** the code. It states what the feature does, its limits and where
  its code and tests are.
- `tests/test_docs.py` fails if a source file is not mentioned in any page.

## 3. Keep the architecture

- MVC, with clean architecture layers. [docs/architecture.md](docs/architecture.md) says what belongs
  where.
- Imports point inwards. `tests/test_architecture.py` fails if they do not.
- Business rules never depend on FastAPI, SQLite, a PDF library or a model provider.

## 4. Names and style

| Where | Rule |
| --- | --- |
| JavaScript | `camelCase` for functions and variables |
| Python classes | `PascalCase` |
| Python functions and variables | `snake_case`, as [PEP 8](https://peps.python.org/pep-0008/#naming-conventions) asks |
| JSON fields | `snake_case`, the same as the Python models |
| Everything | English names. Say why in a comment, not what |

`uv run ruff check .` and `uv run ruff format --check .` must pass.

## 5. Review before you call it done

A feature is finished only after all of these, in this order:

1. The tests and lint pass.
2. A code review with the
   [requesting-code-review](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review)
   skill from Superpowers, by a reviewer that did not write the code.
3. Each finding is checked against the code. Confirmed ones are fixed. A finding you reject needs a
   written reason.
4. The tests and lint pass again, and the feature has been used once in the running app.
5. Its page is up to date.

Only then say that the feature is done.

## 6. Red flags: stop

- A key, token or password in a tracked file. Keys live only in `.env`, which Git ignores.
- Client documents, or any personal data, in the repository.
- Text from a model or a document put on the page as HTML.
- A finding shown without a checked quote.
- Wording that says a company is uninsured, or should buy a policy.
- A skipped or weakened test, or a claim in the docs that nobody has checked.
- Code written before the feature page was read.
