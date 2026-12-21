"""
Capability data for the active company profile (see shared/company_profiles.py).
Pick or create the company on the setup page (/setup).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shared"))
from company_profiles import get_active  # noqa: E402


def get_capabilities_for_matching(company: dict | None = None) -> str:
    """Return a formatted string of capabilities suitable for LLM context."""
    company = company or get_active()
    lines = []
    for cap in company["capabilities"].values():
        lines.append(f"## {cap['name']}")
        lines.append(cap["summary"])
        lines.append("Key offerings:")
        for h in cap["highlights"]:
            lines.append(f"  - {h}")
        lines.append(f"Relevant keywords: {', '.join(cap['keywords'][:10])}")
        lines.append("")
    return "\n".join(lines)


def get_capability_keywords(company: dict | None = None) -> list[str]:
    """Flat list of all capability keywords for quick matching."""
    company = company or get_active()
    keywords = []
    for cap in company["capabilities"].values():
        keywords.extend(cap["keywords"])
    return list(set(keywords))
