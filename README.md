# Cover gap agent

An agent that reads a company's annual report, HSE reports and insurance schedule, then lists
possible cover gaps for a commercial insurance broker to review. Each finding links to a quote on
its source page.

The focus is workforce risk. It connects hazards, incidents and controls for each job group to the
cover that should respond, for example agency workers whom an employers' liability policy excludes.

> Status: prototype. It has been run on one real annual report and on two small synthetic cases.
> No broker has checked its findings.

## Try it on a real report

The example is Cranswick plc, a UK food producer: [Annual Report 2026 (PDF)](https://s3.eu-west-1.amazonaws.com/cranswick-2021/Cranswick_AR26_Spreads.pdf),
198 pages, year ended 28 March 2026.

You need [uv](https://docs.astral.sh/uv/). Opening the saved run needs no API key.

```bash
git clone https://github.com/hrzjanati/cover-gap-agent && cd cover-gap-agent
uv sync
uv run covergap   # http://localhost:8400
```

1. Choose **Open Cranswick 2026 run**. This is saved model output, not a mock-up.
2. Pick a finding, then a quote. Follow the link to that page of the published PDF.
3. Accept or reject each finding, sign off, and open the report.

One finding worth checking is the link between a higher RIDDOR injury rate and pig handling (page
23). The report does not mention employers' liability cover, so the agent asks the broker to confirm
it. That is a question, not a claim that the company is uninsured. An annual report rarely lists
policies. A real review would add the insurance schedule and HSE reports.

**What went wrong in this run:** three extracted quotes were not in the document, so the code
rejected them. For the pig handling injuries, the model also cited animal welfare cameras as a
control, which is weak evidence of worker safety. Quote checks cannot catch that kind of error.

To run it live, download the PDF, add a key and upload the file. The page shows the stage, the
percentage done and an estimate of the time left.

```bash
cp .env.example .env   # then set AVALAI_API_KEY
```

This uses `deepseek-v4.1-flash` through [AvalAI](https://docs.avalai.ir/en/). The saved run took
about 4 minutes and used 328,000 tokens, about $0.10 at list price. Results vary between runs. The
saved file keeps only the 67 quotes that its findings cite, out of 173 that passed the check.
Without an AvalAI key, the app uses the Claude API (`ant auth login` or `ANTHROPIC_API_KEY`). That
path has not been run live.

**Open fictional sample** shows a second case with an insurance schedule and HSE report. Its findings
were written by hand to show the interface.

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

Long reports are read in parts, in parallel. The model proposes and plain code checks:

- **Quotes** must appear on the page the model named. Failures get one repair round, and every
  failed attempt stays visible.
- **Findings** must cite a verified fact that shows the exposure or a policy problem, or they are
  dropped.
- **Cover** counts as evidenced only if a verified policy fact is cited. Otherwise it becomes unclear.
- **Reports** need a decision on every finding and a sign-off. Any later change cancels the sign-off.

These checks prove that a quote exists. They do not prove that the model read it correctly, which is
why a broker decides.

## Evals

`evals/` holds two fictional companies with labelled facts and findings. The documents include an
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
| Labelled findings found | 100% |
| Cover status correct | 100% |
| Personal details or planted text leaked | 0 of 6 runs |

Read these figures with care. An earlier version missed the agency worker gap in 2 of 3 runs, and I
fixed the prompt using these same cases. There is no held-out set, so this is a regression check and
not an accuracy claim. The Cranswick run has no labelled answers and is not scored.

## Limits

- PDFs need a text layer. There is no OCR, and unreadable pages are listed.
- Workers are described by job group. The prompt forbids names and medical details, but no code
  filter enforces that, and the source page view shows the original text.
- It has no login and listens on localhost only. Do not expose it to a network as it is.
- Document text goes to the configured model provider: AvalAI and DeepSeek, or Anthropic. Use public
  documents only unless your client has agreed to that. Extracted text stays in a local SQLite file until you delete
  the case. Uploaded PDFs are not kept.
- It does not price risk, confirm cover or give advice.

## Development

```bash
uv run pytest
uv run ruff check .
uv run python evals/make_cases.py   # rebuilds the synthetic PDFs
```
