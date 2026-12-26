# Using the agent

| Where | Install | Key | What you can do |
| --- | --- | --- | --- |
| [Online demo](https://hrzjanati.github.io/cover-gap-agent/) | No | No | Review the saved cases, sign off, open the report |
| [GitHub Codespaces](https://codespaces.new/hrzjanati/cover-gap-agent) | No, but you need a GitHub account | For your own PDFs | Everything, in a private cloud machine on your own account |
| Your computer | Yes, see below | For your own PDFs | Everything |

## What you need

- macOS or Linux. Windows has not been tested
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python 3.13 and the packages
- A model key, only if you want to analyse your own PDFs

## 1. Install and open

```bash
git clone https://github.com/hrzjanati/cover-gap-agent
cd cover-gap-agent
uv sync
uv run covergap
```

Open <http://localhost:8400>. Stop the app with Ctrl+C.

## 2. Look at the saved run, no key needed

Choose **Cranswick 2026**. It is saved model output from a public 198-page annual report.

![Risk overview for Cranswick plc](images/overview.jpg)

- **Risk index** shows where to look first: people, goods, or sites and operations.
- **Severity and likelihood** counts the findings in each cell. Select a number to filter the list.
- **Care needed by job group** ranks the groups of workers.
- **Start the conversation here** gives the three findings to raise first.

Use the menu at the top to change the language, and the button beside it for the light or dark theme.

The index is a ranking aid. It is not the probability of an accident or a claim.

## 3. Check a finding

![A finding with its evidence and source page](images/finding.jpg)

1. Read the weak point, the related cover and the question for the client.
2. Open **Evidence** and select a quote. The source appears beside it, with a link to that page of the
   published PDF.
3. Choose **Accept** or **Reject**, and add a note if you want one. Rejected findings leave the index.
4. When every finding has a decision, choose **Sign off**, then **Open report**.

| Label | Meaning |
| --- | --- |
| Evidenced | A cited policy passage names this cover |
| Unclear | Insurance is mentioned, but not enough to confirm this cover |
| Not found in these documents | The documents do not mention it. This does not mean that the company is uninsured |

## 4. Analyse your own PDFs

Create the settings file and add one key:

```bash
cp .env.example .env
```

| Provider | Line in `.env` | Model |
| --- | --- | --- |
| [AvalAI](https://docs.avalai.ir/en/) | `AVALAI_API_KEY=...` | `deepseek-v4.1-flash` |
| [Claude API](https://platform.claude.com/) | `ANTHROPIC_API_KEY=...` | `claude-opus-5-6`. This path has not been run live |

If both are set, AvalAI is used. Git ignores `.env`, so the key stays on your computer. Never commit a
key.

Restart the app, enter a company name, add up to six text-based PDFs to the dashed box and select
**Analyse documents**. The annual report is enough to start. An insurance schedule and HSE reports give better
answers.

![Progress of a running analysis](images/progress.jpg)

The 198-page example took about 3.5 minutes and cost about $0.11 with DeepSeek at list price. You can
reload the page while it runs.

Document text is sent to the provider you choose. Use public documents only, unless your client has
agreed to that.

## Problems

| What you see | What to do |
| --- | --- |
| No Claude API credentials found | No key was read. Check `.env` in the project folder, then restart |
| The provider rejected the key | Check the key for missing characters |
| Rate limited or out of credit | Wait a minute, then check the credit with the provider |
| Could not be reached | Check that your network allows the provider's address |
| Sample files are not installed | The fictional sample needs a clone of the repository, not an installed package |
| Another analysis is running | Wait for it to finish. The app runs one at a time |
| Pages without readable text | The PDF is a scan. Run OCR on it first |
| Port 8400 is in use | Stop the other copy, or start with `PORT=8401 uv run covergap` |

## Reaching the services from the UK

On 26 December 2026 I sent requests from four networks in London and Maidenhead with
[Globalping](https://globalping.io/). GitHub, PyPI, the Cranswick PDF and the AvalAI API all answered.
The AvalAI request had no key, so this shows that the API is reachable from the UK. It does not test a
full analysis from there. A company network may have its own rules.

## Remove your data

Delete a case from the start page to remove its extracted text. Uploaded PDFs are not kept.
