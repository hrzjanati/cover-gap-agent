# How it works, step by step

The agent helps a commercial insurance broker prepare for a client conversation. It finds where the
company is exposed, links each weak point to the cover that should respond, and suggests what to
ask. The broker decides what to do with it.

It never says that a company is uninsured, recommends buying a policy or states a premium. Public
documents cannot support those claims.

The examples below come from the saved run on the
[Cranswick plc Annual Report 2026](https://s3.eu-west-1.amazonaws.com/cranswick-2021/Cranswick_AR26_Spreads.pdf).

## 1. Read the PDFs

`infrastructure/pdf.py` takes the text of each page and keeps the page number. Scanned pages have no text, so
they are listed for the broker instead of being skipped silently. The PDF itself is not stored.

## 2. Extract facts, each with a quote

A 198-page report is split into 20 parts, and up to eight are read at once. Reading in parts stops
details in the middle of a long report from being missed.

For each part, the model returns facts: activities, assets, hazards, incidents, controls and
existing insurance. Every fact needs an exact quote and its page number.

## 3. Check every quote with code

`services/evidence.py` looks for the quote on the page that the model named. It allows for line breaks and
different quotation marks, but not for changed words. A quote that fails gets one repair attempt.
Every failed attempt stays visible on the page.

This proves that the words are in the document. It does not prove that the model understood them.

## 4. Find weak points and link them to cover

The model now sees only checked facts, never the raw report. It writes findings. Each one has:

- the weak point and the quotes that show it
- the controls that the company already has
- the cover that should respond, and whether the documents mention it
- a question for the client
- one sentence on why it is worth raising now

## 5. Take a second look at the workforce

An early run extracted that Cranswick uses 3,188 agency employees (page 82), then left them out of
every finding. Code now lists workforce facts that no finding uses, and the model must look at them
again. Facts that remain unused are shown to the broker.

## 6. Apply the rules that should not depend on a model

- A finding needs a checked fact behind it, or it is dropped.
- If the exposure is only implied by a control, such as dust extraction, the finding says so.
- Cover is **evidenced** only if a cited policy passage names it.
- A general line such as "comprehensive insurance coverage" names no cover. It makes every cover
  **unclear**, in the same way each time.
- [Employers' liability insurance](https://www.gov.uk/employers-liability-insurance) is compulsory
  for most employers in Great Britain. When no policy is shown, the finding asks about limits and
  excluded workers. It does not suggest that the cover is missing.

## 7. Score and rank

`models/risk.py` multiplies severity (1 to 3) by likelihood (1 to 3). The model gives the first estimate on
a fixed scale, and the arithmetic is code.

| Area | What it holds |
| --- | --- |
| People (HSE) | Injury and ill health, by job group |
| Goods and products | Product liability, stock spoilage, goods in transit |
| Sites and operations | Everything else, such as fire, flood, cyber and customer default |

Each index is the average of the three worst findings, as a percentage of the maximum. 60 or more is
"high caution" and 30 or more is "extra care". These limits are my own choice, not a legal or
industry standard. **The index ranks what to look at first. It is not the probability of an accident
or a claim.**

## 8. The broker decides

The broker opens the source page behind each quote, then accepts or rejects the finding. Rejected
findings leave the score. The report opens only when every finding has a decision and the broker has
signed off. Any later change cancels the sign-off.

## Safety standards behind the workforce part

| Source | Why it matters here |
| --- | --- |
| [Health and Safety at Work etc. Act 1974, section 2](https://www.legislation.gov.uk/ukpga/1974/37/section/2) | The employer's general duty to its employees |
| [Management of Health and Safety at Work Regulations 1999, regulation 3](https://www.legislation.gov.uk/uksi/1999/3242/regulation/3) | Requires a suitable and sufficient risk assessment, for employees and for others affected by the work |
| [HSE: steps to manage risk](https://www.hse.gov.uk/simple-health-safety/risk/steps-needed-to-manage-risk.htm) | Judge how likely harm is and how serious it could be. This is the basis for the two scales |
| [RIDDOR reportable incidents](https://www.hse.gov.uk/riddor/types-of-reportable-incidents.htm) | Explains the injury rates that companies publish |
| [ISO 45001](https://www.iso.org/insights/iso-45001-explained) | International standard for safety management systems. Certification is voluntary |
| [ILO Conventions 155 and 187](https://www.ilo.org/topics-and-sectors/safety-and-health-work/safe-and-healthy-working-environment-fundamental-principle-and-right-work) | The global baseline for a safe and healthy workplace |

The agent does not check compliance with any of these. It uses them to frame the questions.

## Where to look in the code

| Step | File |
| --- | --- |
| Workflow | [`analysis/services/analysis.py`](../src/covergap/analysis/services/analysis.py) |
| Instructions to the model | [`analysis/services/prompts.py`](../src/covergap/analysis/services/prompts.py) |
| Quote checks and cover rules | [`analysis/services/evidence.py`](../src/covergap/analysis/services/evidence.py) |
| Risk index | [`cases/models/risk.py`](../src/covergap/cases/models/risk.py) |
| Model provider | [`analysis/infrastructure/llm.py`](../src/covergap/analysis/infrastructure/llm.py) |
| Labelled test cases and scorer | [`evals/`](../evals) |
