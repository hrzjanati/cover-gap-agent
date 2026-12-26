# Cover gap agent

An agent that reads a company's annual report, HSE reports and insurance schedule, then lists
possible cover gaps for a commercial insurance broker to review. Each finding links to a quote on
its source page.

The focus is workforce risk. It connects hazards, incidents and controls for each job group to the
cover that should respond, for example agency workers whom an employers' liability policy excludes.

> Status: prototype. The workflow, interface and scorer are tested. The evals have not been run
> against the live model yet, so there are no accuracy figures here.

## Try it

You need [uv](https://docs.astral.sh/uv/). The sample case needs no API key.

```bash
uv sync
uv run covergap   # http://localhost:8400
```

Choose **Open sample case**. Its company is fictional and its findings were written by hand to show
the interface. They are not model output. One quote is wrong on purpose, so you can see it rejected.

To analyse your own PDFs, sign in to the Claude API first:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

## How it works

```mermaid
flowchart LR
  A[PDF pages] --> B[Extract facts with quotes]
  B --> C{Quote on the stated page?}
  C -- no, first time --> D[Repair once]
  D --> C
  C -- verified facts only --> E[Assess risks and cover]
  E --> F[Check every fact reference]
  F --> G[Broker accepts or rejects]
  G --> H[Report after sign-off]
```

The model proposes and plain code checks:

- **Quotes** must appear on the page the model named. Failures get one repair round, and every
  failed attempt stays visible.
- **Findings** must cite at least one verified fact that shows the exposure, or they are dropped.
- **Cover** counts as evidenced only if a verified policy fact is cited. Otherwise it becomes unclear.
- **Reports** need a decision on every finding and a sign-off. Any later change cancels the sign-off.

These checks prove that a quote exists. They do not prove that the model read it correctly, which is
why a broker decides.

## Evals

`evals/` holds two fictional companies with labelled facts and findings. The documents include an
exclusion that matters, contradictory injury counts, an expired policy, a named person's medical
detail that must not surface, and an instruction planted in the text.

```bash
uv run python evals/run.py --runs 3   # calls the Claude API and costs money
```

It reports first-pass quote validity, fact recall, finding recall, cover status accuracy and leaks.
Two small synthetic cases can catch regressions, but they cannot show how it performs on real files.

## Limits

- PDFs need a text layer. There is no OCR, and unreadable pages are listed.
- Workers are described by job group. The prompt forbids names and medical details, but no code
  filter enforces that, and the source page view shows the original text.
- It has no login and listens on localhost only. Do not expose it to a network as it is.
- Document text goes to the Claude API. Extracted text stays in a local SQLite file until you delete
  the case. Uploaded PDFs are not kept.
- It does not price risk, confirm cover or give advice.

## Development

```bash
uv run pytest
uv run ruff check .
uv run python evals/make_cases.py   # rebuilds the synthetic PDFs
```
