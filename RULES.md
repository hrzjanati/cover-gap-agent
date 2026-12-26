# Project rules

These rules apply to everyone who changes this project, people and coding agents alike. A change that
breaks one is not finished.

## 1. Read before you write

Before writing any code, read:

1. this file
2. [docs/README.md](docs/README.md), then [docs/architecture.md](docs/architecture.md)
3. the page in [docs/features/](docs/features/) for the feature you are changing
4. [docs/ui-guide.md](docs/ui-guide.md), if you touch the page

If a page and the code disagree, find out which is right and fix the other in the same change.

## 2. Every feature has a page

- One Markdown file for each feature, in `docs/features/`. Start from
  [the template](docs/features/_template.md).
- Write or update the page **before** the code. It states what the feature does, its limits and where
  its code and tests are.
- `tests/test_docs.py` fails if a source file is not mentioned in any page.

## 3. Keep the architecture

- One folder for each app: `analysis`, `cases`, `web`. Each app holds its own MVC layers and its own
  `tests/`. [docs/architecture.md](docs/architecture.md) says what belongs where.
- The page is made of components, one in each file. A new part of the page is a new component.
- Conversions and shared logic live in `helpers/`, in Python and in JavaScript. Look there first, and
  add to it instead of writing the same thing again.
- Every HTML template extends `base.html`.
- Imports point inwards. `tests/test_architecture.py` fails if they do not.
- Business rules never depend on FastAPI, SQLite, a PDF library or a model provider.

## 4. Names and style

| Where | Rule |
| --- | --- |
| JavaScript | `camelCase` for functions and variables |
| Python classes | `PascalCase` |
| Python functions and variables | `snake_case`, as [PEP 8](https://peps.python.org/pep-0008/#naming-conventions) asks |
| JavaScript files | `kebab-case`, one component in each |
| JSON fields | `snake_case`, the same as the Python models |
| Everything | English names. Say why in a comment, not what |

`uv run ruff check .` and `uv run ruff format --check .` must pass.

## 5. Text and languages

- Every text on the page comes from `locale/*.json`, in all four languages: English, Spanish, French
  and Austrian German. No text for people inside a component. Exception: text that is stored with a
  finding, such as notes and rejection reasons, stays in English.
- An error has a code, and each language has a text for that code.

## 6. No dead code, no duplicate code

- Delete code that nothing uses: functions, exports, files, styles, texts and packages.
- Do not copy code. Move it to a helper and use it from both places.
- `tests/test_dead_code.py` runs [Vulture](https://github.com/jendrikseipp/vulture) and checks the
  scripts, styles and copied blocks. `web/tests/test_locales.py` finds unused texts.
- One exception: `demo/demo.js` repeats the risk index and the report, because the online demo has no
  server. `tests/test_demo.py` compares both results.

## 7. Two skills before you call it done

A feature is finished only after all of these, in this order:

1. The tests and lint pass. A change to the page has a test in a real browser.
2. **Dead code skill:**
   [refactor-clean](https://github.com/affaan-m/ECC/blob/main/commands/refactor-clean.md) from
   [affaan-m/ECC](https://github.com/affaan-m/ECC). For Python it uses Vulture.
3. **Code review skill:**
   [requesting-code-review](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review)
   from [obra/superpowers](https://github.com/obra/superpowers), by a reviewer that did not write the
   code.
4. Each finding is checked against the code. Confirmed ones are fixed. A finding you reject needs a
   written reason.
5. The tests and lint pass again, and the feature has been used once in the running app.
6. Its page is up to date.

Only then say that the feature is done.

## 8. Red flags: stop

- A feature called done before both skills in rule 7 were run on it.
- Dead code or duplicate code.
- Logic for conversions inside a component, a route or a use case, instead of a helper.
- Text for people outside `locale/`, or a text missing in one language.

- A key, token or password in a tracked file. Keys live only in `.env`, which Git ignores.
- Client documents, or any personal data, in the repository.
- Text from a model or a document put on the page as HTML.
- A finding shown without a checked quote.
- Wording that says a company is uninsured, or should buy a policy.
- A skipped or weakened test, or a claim in the docs that nobody has checked.
- Code written before the feature page was read.
