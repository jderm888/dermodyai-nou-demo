# dermodyai-nou-demo

AI agents for proposal generation and BD research that work for any defense contractor:
set up a company on the **Company setup** page (see below). Ships with a **Lockheed Martin** demo
profile active by default (illustrative demo data — not affiliated with or endorsed by Lockheed Martin).

## Quick start (demo)

From this folder, in Terminal:

```bash
./start_demo.sh
```

It installs what each agent needs, asks for your Anthropic API key on the first run, runs a
checkup (key works, credits available, USASpending.gov reachable), starts both agents, and opens
them in your browser. Press Ctrl+C in that window to stop. The manual steps are below.

## Structure

- `/proposal-agent` — Agent responsible for generating proposals
- `/bd-research-agent` — Agent responsible for business development research
- `/shared` — Shared company profiles (`company_profiles.py`) used by both agents

## Setup

Requires Python 3.10+. Proposal generation and optional Claude BD analysis require funded Anthropic API access. BD source reports do not require an Anthropic key or credits.

Each agent is a separate FastAPI app with its own dependencies. In each agent folder, create a `.env` file:

```
ANTHROPIC_API_KEY=sk-ant-...
```

`.env` is gitignored — never commit it.

## Proposal Agent (RFP → proposal draft)

```bash
cd proposal-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000, upload an RFP (PDF) or paste its text — or click **Load Sample RFP**
for a fictional Army interceptor production RFP. The agent:

1. Extracts requirements from the RFP
2. Matches them to the active company's capabilities (`shared/company_profiles.py`)
3. Streams a draft proposal

## BD Research Agent (opportunity scoring + BD brief)

```bash
cd bd-research-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

Open http://localhost:8001. The agent pulls awards from USASpending.gov (no key needed) and, optionally, open solicitations from SAM.gov, filtered by the active company's NAICS profiles. It scores each opportunity and streams a BD Intelligence Brief.

**SAM.gov key (optional):** get a free key at https://sam.gov/profile → API keys, then paste it into the form in the app. Without it, only USASpending.gov data is used.

## Model

Both agents use `claude-sonnet-5-5`, set by `MODEL` at the top of each `agent.py`.

## Company setup (any defense contractor)

Both agents work for whichever company is **active**. Pick or create it on the setup page:
**http://localhost:8000/setup** (also linked as "Company setup" at the top of both agents).

To set up a new company:
1. Click **+ New company**.
2. Paste their capability statement or the text of their website's About/Capabilities pages,
   then click **Draft profile with Claude**. It fills in the form and lists what to verify.
3. Review the form, especially NAICS codes and small-business / set-aside status, then **Save**.

You can also fill the form by hand. Saving with "Make this the active company" switches both
agents right away (reload their pages); no restart needed.

What the agents use from a profile:
- **Company overview** feeds the BD agent's scoring and brief (size, set-aside eligibility,
  customers, contracts already held).
- **Capabilities** are what the RFP agent matches RFP requirements against.
- **BD focus areas** are the NAICS codes the BD agent searches. The **SAM.gov NAICS** list
  (up to 3) keeps open-solicitation lookups under the free SAM.gov key's daily limit.

Saved profiles live in `shared/profiles/` on your computer and are gitignored, since they hold
client information. Two demo profiles are built in: **Lockheed Martin** (large prime; the BD agent
treats small-business set-asides as teaming opportunities and Lockheed-held awards as incumbent
positions to defend) and **NOU Systems** (small business, Huntsville). Their content is illustrative,
drawn from public high-level descriptions, not internal company data. Editing a demo profile saves
your own copy; **Restore original** brings the demo version back.

Before any company is picked, `COMPANY_PROFILE` in `.env` decides (default `lockheed_martin`).
The **Load Sample RFP** button is a fictional Army interceptor RFP, which suits the Lockheed demo;
for other companies, paste one of their real RFPs.

## BD source report mode (no AI credits)

The default **Source report (no AI credits)** mode fetches live source records and
builds a five-section factual report without contacting Anthropic. It does not
assign pursuit scores or generate strategic recommendations. Select **Claude
analysis** explicitly for AI scoring and briefs; those require API credits.

SAM lookups use the selected focus areas intersected with the profile's capped
NAICS list (up to three requests for Lockheed, with early stopping at the result
limit). A non-overlapping focus selection skips SAM. SAM quota reset timing is
provider-controlled; a 429 is reported, not treated as an invalid key.

Existing awards are labeled separately from SAM notices. Market totals cover the
last 730 days. API/scoring failures remain warnings rather than fake results.
New research hides the prior report to prevent mixing old and new runs.

Validation: `bd-research-agent/.venv/bin/python -m unittest discover -s tests -v`
