# Cover gap agent

An agent that helps a commercial insurance broker prepare for a client conversation. It reads a
company's annual report, HSE reports and insurance schedule, finds where the company is exposed, and
links each weak point to the cover that should respond. Every finding comes with a quote, its source
page and a question for the client.

Workforce risk comes first: hazards, incidents and controls for each job group, for example agency
workers whom an employers' liability policy excludes.

**[How it works, step by step](docs/how-it-works.md)** explains each stage, the risk index and the
safety standards behind it.

**[Open the online demo](https://hrzjanati.github.io/cover-gap-agent/)**: review the saved Cranswick run in your browser.
Nothing to install, and no key needed.

![Risk overview for Cranswick plc](docs/images/overview.jpg)

**[Usage guide](docs/usage.md)** covers installation, reviewing a finding, analysing your own PDFs and
common problems.

> Status: prototype. It has been run on one real annual report and on three small synthetic cases.
> No broker has checked its findings.

## Run it on your computer

The example is Cranswick plc, a UK food producer: [Annual Report 2026 (PDF)](https://s3.eu-west-1.amazonaws.com/cranswick-2021/Cranswick_AR26_Spreads.pdf),
198 pages, year ended 28 March 2026.

You need [uv](https://docs.astral.sh/uv/). Opening the saved run needs no API key.

```bash
git clone https://github.com/hrzjanati/cover-gap-agent && cd cover-gap-agent
uv sync
uv run covergap   # http://localhost:8400
```

1. Choose **Cranswick 2026**. This is saved model output, not a mock-up.
2. Start with the risk index and the severity and likelihood grid. Select a number to filter the list.
3. Open the evidence of a finding, pick a quote and follow the link to that page of the PDF.
4. Accept or reject each finding, sign off, and open the report.

Two findings to check are the link between a higher RIDDOR injury rate and pig handling (page 23),
and the 3,188 agency workers (page 82). The report names no employers' liability policy, so the agent
asks about it. That is a question, not a claim that the company is uninsured. A real review would add
the insurance schedule and HSE reports.

**What is still weak in this run:** one extracted quote was not in the document, so the code rejected
it. For pig handling injuries, the model again cited animal welfare cameras as a control, which is
weak evidence of worker safety. Quote checks cannot catch that. Severity and likelihood are the
model's estimates, so the risk index can change between runs.

To run it live, download the PDF, add a key and upload the file. The page shows the stage, the
percentage done and an estimate of the time left.

```bash
cp .env.example .env   # then set AVALAI_API_KEY
```

This uses `deepseek-v4.1-flash` through [AvalAI](https://docs.avalai.ir/en/). The saved run took
about 3.5 minutes and used 342,000 tokens, about $0.11 at list price. Results vary between runs. The
saved file keeps 72 of the 158 quotes that passed the check: those that findings cite, and workforce
facts that no finding uses.
Without an AvalAI key, the app uses the Claude API (`ant auth login` or `ANTHROPIC_API_KEY`). That
path has not been run live.

**Fictional sample** shows a second case with an insurance schedule and HSE report. Its findings
were written by hand to show the interface.

## How it works

```mermaid
flowchart LR
  A[PDF pages] --> B[Extract facts with quotes]
  B --> C{Quote on the stated page?}
  C -- no, first time --> D[Repair once]
  D --> C
  C -- verified facts only --> E[Find weak points and link cover]
  E --> R[Second look at unused workforce facts]
  R --> F[Check references, score and rank]
  F --> G[Broker accepts or rejects]
  G --> H[Report after sign-off]
```

Long reports are read in parts, in parallel. The model proposes and plain code checks:

- **Quotes** must appear on the page the model named. Failures get one repair round, and every
  failed attempt stays visible.
- **Findings** must cite a verified fact, or they are dropped. An exposure that is only implied by a
  control is marked as inferred.
- **Cover** counts as evidenced only if a cited policy fact names it. A general insurance statement
  makes it unclear.
- **The risk index** is severity times likelihood, worked out in code. It ranks what to look at first.
  It is not the probability of an accident.
- **Reports** need a decision on every finding and a sign-off. Any later change cancels the sign-off.

These checks prove that a quote exists. They do not prove that the model read it correctly, which is
why a broker decides.

## Evals

`evals/` holds three fictional companies with labelled facts and findings. The documents include an
exclusion that matters, contradictory injury counts, an expired policy, a named person's medical
detail that must not surface, and an instruction planted in the text.

```bash
uv run python evals/run.py --runs 3   # calls the model and costs money
```

It reports first-pass quote validity, fact recall, finding recall, cover status accuracy and leaks.
Result for `deepseek-v4.1-flash` on 26 December 2026, three runs of each case:

| Measure | Result |
| --- | --- |
| First-pass quote validity | 100% |
| Labelled facts found | 100% |
| Labelled findings found | 47 of 48 |
| Cover status correct | 100% |
| Personal details or planted text leaked | 0 of 9 runs |

Read these figures with care. The miss was a chilled stock finding in one run. I tuned the prompt on
two of the cases. The third, Holmere, was written before its first run and not used for tuning, and
all three of its runs found every labelled item. I wrote its labels too, and it is small, so this is
a regression check and not an accuracy claim. The Cranswick run has no labelled answers and is not
scored.

## Limits

- PDFs need a text layer. There is no OCR, and unreadable pages are listed.
- Workers are described by job group. The prompt forbids names and medical details, but no code
  filter enforces that, and the source page view shows the original text.
- The page is translated. Findings, quotes and the report are not.
- It has no login and listens on localhost only. Do not expose it to a network as it is.
- Document text goes to the configured model provider: AvalAI and DeepSeek, or Anthropic. Use public
  documents only unless your client has agreed to that. Extracted text stays in a local SQLite file until you delete
  the case. Uploaded PDFs are not kept.
- It does not price risk, confirm cover or give advice.

## Architecture

Three apps, `analysis`, `cases` and `web`, each with its own MVC layers and tests. Imports point
inwards, and a test enforces it. The page is made of small components in plain JavaScript, follows
Material Design 3, and comes in English, Spanish, French and Austrian German, with a light and a dark
theme. See [Architecture](docs/architecture.md), the [UI guide](docs/ui-guide.md) and
[all documentation](docs/README.md).

## Development

Read [RULES.md](RULES.md) first.

```bash
uv run pytest                       # needs Node.js and Google Chrome
uv run ruff check .
uv run python evals/make_cases.py   # rebuilds the synthetic PDFs
uv run python demo/build.py site    # builds the online demo
```
