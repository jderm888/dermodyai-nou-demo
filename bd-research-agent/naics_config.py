"""
NAICS code profiles for the active company profile (see shared/company_profiles.py).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shared"))
from company_profiles import get_active  # noqa: E402


def naics_profiles(company: dict | None = None) -> dict:
    """Focus areas (label, NAICS codes) of the active company, keyed by id."""
    return (company or get_active())["naics_profiles"]


def all_naics_codes(company: dict | None = None) -> list[str]:
    """Flattened deduplicated list of all the company's NAICS codes."""
    return sorted(set(code for p in naics_profiles(company).values() for code in p["codes"]))


def sam_naics_codes(company: dict | None = None) -> list[str]:
    """Capped NAICS list for SAM.gov lookups (SAM has a low daily request limit and
    only accepts one NAICS per request). Falls back to the first 3 known codes."""
    company = company or get_active()
    return company.get("sam_naics") or all_naics_codes(company)[:3]

# DoD agency toptier codes (USASpending.gov)
DOD_AGENCIES = [
    {"type": "awarding", "tier": "toptier", "name": "Department of Defense"},
]

SET_ASIDE_LABELS = {
    "SBA": "Small Business",
    "8A": "8(a) Set-Aside",
    "HZC": "HUBZone",
    "HZS": "HUBZone Sole Source",
    "SBP": "Small Business Set-Aside (Partial)",
    "WNN": "Women-Owned Small Business",
    "WOSB": "WOSB Set-Aside",
    "ESB": "Emerging Small Business",
    "VSB": "Very Small Business",
    "NONE": "Full & Open",
    "": "Full & Open",
}
