"""
BD Research Agent — Claude-powered analysis layer.

Takes raw opportunity/award data from SAM.gov and USASpending.gov,
then produces:
  1. Per-opportunity pursuit scores + rationale (JSON)
  2. A streaming BD Intelligence Brief (Markdown)
"""

import json
import re
import sys
import traceback
from datetime import date
from typing import AsyncIterator

from dotenv import load_dotenv
load_dotenv()

import anthropic

from naics_config import get_active

MODEL = "claude-sonnet-5-5"


# ---------------------------------------------------------------------------
# Step 1: Score and classify opportunities
# ---------------------------------------------------------------------------

SCORE_SYSTEM = """You are a BD analyst for a defense contractor. Your job is to
evaluate contract opportunities and awards for strategic fit. Be concise and realistic.
Respond with valid JSON only — no markdown fences."""

SCORE_USER = """Evaluate these contract opportunities/awards for {company_name}.

TODAY'S DATE: {today}
For awards, "amount" is total obligated over the life of the award and end_date is the
period-of-performance end, not a proposal due date. Only flag "Expiring Soon" if the end
date is after today and within 12 months; if it is already past, flag "Ended".

COMPANY PROFILE:
{company}

OPPORTUNITIES/AWARDS DATA:
{data}

For each item, return a JSON array where each element has:
{{
  "id": "the award_id or notice_id or sol_number",
  "title": "short title (max 60 chars)",
  "pursuit_score": 1-10,
  "priority": "High" | "Medium" | "Low" | "Monitor",
  "rationale": "1-2 sentences on fit",
  "key_factors": ["2-3 bullet factors"],
  "estimated_value_m": estimated value in $M as a number or null,
  "deadline": "YYYY-MM-DD response deadline (solicitations) or period-of-performance end (awards), or null",
  "date_type": "Due" for a solicitation response deadline, "Ends" for an award end date,
  "agency_short": "short agency name",
  "naics": "NAICS code",
  "set_aside": "set-aside type or 'Full & Open'",
  "flags": ["list of notable flags: e.g. 'Recompete', 'Incumbent Risk', 'Expiring Soon', 'AL location', 'Small Biz Only', 'Incumbent: Us', 'Teaming Opportunity']"
}}

Return ONLY the JSON array, nothing else."""


def score_opportunities(opportunities: list[dict]) -> list[dict]:
    """Score a list of opportunities/awards for the active company's fit."""
    if not opportunities:
        return []
    company = get_active()

    # Trim to avoid token overflow — send up to 30 items
    sample = opportunities[:30]
    data_str = json.dumps(sample, indent=2, default=str)

    try:
        response = anthropic.Anthropic().messages.create(
            model=MODEL,
            max_tokens=16384,
            system=SCORE_SYSTEM,
            messages=[
                {
                    "role": "user",
                    "content": SCORE_USER.format(
                        company_name=company["name"],
                        company=company["bd_context"],
                        data=data_str,
                        today=date.today().isoformat(),
                    ),
                }
            ],
        )
    except Exception:
        print("ERROR in score_opportunities — Claude API call failed:", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        raise RuntimeError("Claude analysis unavailable. Check API billing or choose Source report (no AI credits).") from None
    raw = "".join(b.text for b in response.content if b.type == "text").strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        scored = json.loads(raw)
    except json.JSONDecodeError:
        # Model output was likely truncated mid-array; salvage complete objects.
        scored = _salvage_json_array(raw)
        if not scored:
            raise RuntimeError("Claude returned incomplete scoring JSON. Retry or use Source report mode.")
    if isinstance(scored, list) and all(isinstance(x, dict) and "pursuit_score" in x for x in scored):
        return sorted(scored, key=lambda x: x.get("pursuit_score", 0), reverse=True)
    raise RuntimeError("Claude returned an invalid scoring result.")


def _salvage_json_array(raw: str) -> list[dict]:
    """Recover the leading complete objects from a truncated JSON array."""
    if not raw.lstrip().startswith("["):
        return []
    decoder = json.JSONDecoder()
    remaining = raw.lstrip()[1:].lstrip()
    result = []
    while remaining:
        try:
            value, end = decoder.raw_decode(remaining)
        except json.JSONDecodeError:
            break
        if not isinstance(value, dict):
            break
        result.append(value)
        remaining = remaining[end:].lstrip()
        if not remaining.startswith(","):
            break
        remaining = remaining[1:].lstrip()
    return result



# ---------------------------------------------------------------------------
# Step 2: Stream BD Intelligence Brief
# ---------------------------------------------------------------------------

BRIEF_SYSTEM = """You are a senior BD strategist for {name}, a defense contractor in {location}.
Write sharp, actionable intelligence briefs. Be specific. Avoid filler."""

BRIEF_USER = """Write a BD Intelligence Brief for {company_name} based on this market data.
TODAY'S DATE: {today}

COMPANY PROFILE:
{company}

FOCUS AREAS: {focus_areas}

SCORED OPPORTUNITIES (top results):
{scored_json}

MARKET CONTEXT (USASpending award totals by sub-agency):
{market_context}

---
Write the following sections in Markdown:

## Executive Summary
(2-3 sentences: what the data shows, top takeaway)

## Top Pursuit Opportunities
(For each High/Medium priority item: 1 paragraph with the opportunity name bolded,
why it fits {company_name}, key risks, recommended next action)

## Market Landscape
(What the award data tells us about spending trends, dominant primes/incumbents,
and where {company_name} can win)

## Recommended BD Actions
(Numbered list of 5-7 specific, actionable steps {company_name} should take in the next 30-60 days)

## Watch List
(Brief notes on Monitor-priority items worth tracking)
"""


async def stream_brief(
    scored: list[dict],
    market_context: str,
    focus_areas: list[str],
) -> AsyncIterator[str]:
    """Async generator: streams the BD Intelligence Brief."""
    company = get_active()
    areas_str = ", ".join(focus_areas) if focus_areas else "all focus areas"
    top = [s for s in scored if s.get("priority") in ("High", "Medium")][:15]

    async with anthropic.AsyncAnthropic().messages.stream(
        model=MODEL,
        max_tokens=8192,
        system=BRIEF_SYSTEM.format(name=company["name"], location=company.get("location") or "the United States"),
        messages=[
            {
                "role": "user",
                "content": BRIEF_USER.format(
                    company_name=company["name"],
                    company=company["bd_context"],
                    today=date.today().isoformat(),
                    focus_areas=areas_str,
                    scored_json=json.dumps(top, indent=2, default=str),
                    market_context=market_context,
                ),
            }
        ],
    ) as stream:
        async for text in stream.text_stream:
            yield text


def build_market_context(agency_spending: dict) -> str:
    """Convert USASpending category data into a readable string for the brief."""
    results = agency_spending.get("results", [])
    if not results:
        return "No aggregate spending data available."
    lines = ["Top DoD sub-agencies by contract spend (selected NAICS):"]
    for r in results[:10]:
        name = r.get("name", "Unknown")
        amount = r.get("amount", 0)
        lines.append(f"  - {name}: ${amount:,.0f}")
    return "\n".join(lines)
