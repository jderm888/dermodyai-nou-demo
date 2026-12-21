"""
Company profiles that both agents are framed around.

Two built-in demo profiles live in this file (Lockheed Martin and NOU Systems). Profiles
created on the setup page (http://localhost:8000/setup) are saved as JSON files in
shared/profiles/, which is gitignored because it holds client data. A saved profile with
the same id as a built-in one replaces it.

The active profile is the one picked on the setup page. Before one is picked, the
COMPANY_PROFILE env var (in each agent's .env) decides, defaulting to lockheed_martin.

Built-in capability content is ILLUSTRATIVE demo data drawn from public, high-level
descriptions of each company. It is not internal company data, contains no real
contract numbers, and does not represent the company's actual positions.
"""

import json
import os
import re
from pathlib import Path

from dotenv import find_dotenv, load_dotenv
load_dotenv(find_dotenv(usecwd=True))  # the agent's .env (uvicorn runs from the agent folder)


LOCKHEED_MARTIN = {
    "name": "Lockheed Martin",
    "location": "Bethesda, MD",
    "disclaimer": "Illustrative demo — not affiliated with or endorsed by Lockheed Martin",
    "bd_context": """
Lockheed Martin is a large prime contractor headquartered in Bethesda, MD, organized into
four business areas:
- Aeronautics: F-35, F-16 Block 70, C-130J, Skunk Works advanced development
- Missiles and Fire Control (MFC): PAC-3 MSE, THAAD, GMLRS, PrSM, JASSM/LRASM, hypersonics
- Rotary and Mission Systems (RMS): Sikorsky (Black Hawk, CH-53K), Aegis, C6ISR, training & simulation
- Space: Orion, GPS III/IIIF, Next-Gen OPIR, Trident II D5, missile warning & tracking

Cross-cutting strengths: digital engineering / MOSA, cyber & mission assurance,
sustainment & logistics, test & evaluation, modeling & simulation.

Typical contracts: $100M to multi-billion, multi-year production, sustainment, and development
Role: prime on major programs; also a key sub/teammate on competitors' programs
Target customers: Army (PEO MS, PEO Aviation, AFC), Air Force (AFLCMC, AFRL), Navy (NAVSEA, NAVAIR),
Space Force (SSC, SDA), MDA, DARPA
Alabama footprint: Huntsville (Redstone Arsenal programs), Courtland (hypersonics), Troy (missile assembly)
Large business — NOT eligible for small-business set-asides. Treat set-aside items as
small-business teaming / supplier-base opportunities, not prime pursuits.
If an award's recipient is Lockheed Martin, treat it as an incumbent position to defend
(recompete risk, follow-on, expansion), not a new pursuit.
""",
    "why_us_guidance": (
        "proven performance at scale on major DoD programs, production capacity and supply "
        "chain depth, integration expertise across air, land, sea, space, and cyber, "
        "digital engineering maturity, and commitment to mission success"
    ),
    "capabilities": {
        "precision_fires_amd": {
            "name": "Precision Fires & Integrated Air and Missile Defense",
            "keywords": [
                "missile defense", "IAMD", "interceptor", "PAC-3", "THAAD", "hit-to-kill",
                "precision fires", "GMLRS", "PrSM", "long range", "JASSM", "LRASM",
                "hypersonic", "fire control", "production",
            ],
            "summary": (
                "Lockheed Martin Missiles and Fire Control designs, produces, and sustains "
                "hit-to-kill interceptors, precision strike weapons, and fire control systems, "
                "with high-rate production lines and a mature supplier base."
            ),
            "highlights": [
                "Hit-to-kill interceptor design and production (PAC-3 MSE, THAAD)",
                "Precision fires family: GMLRS, PrSM, JASSM, LRASM",
                "Hypersonic strike development and production",
                "Production ramp planning and supply chain resilience",
                "Fire control radar and sensor integration",
                "Alabama production footprint (Troy, Courtland) near Redstone Arsenal",
            ],
        },
        "advanced_aircraft": {
            "name": "Advanced Aircraft & Air Mobility",
            "keywords": [
                "fighter", "aircraft", "F-35", "F-16", "C-130", "airlift", "tactical aircraft",
                "Skunk Works", "rapid prototyping", "air vehicle", "avionics", "upgrade",
            ],
            "summary": (
                "Lockheed Martin Aeronautics develops, produces, and modernizes fifth- and "
                "fourth-generation fighters and tactical airlift, with Skunk Works driving "
                "rapid prototyping of next-generation air systems."
            ),
            "highlights": [
                "5th-generation fighter production, modernization, and sustainment (F-35)",
                "F-16 Block 70 production and fleet upgrades",
                "C-130J tactical airlift and special mission variants",
                "Skunk Works rapid prototyping and advanced development",
                "Open-architecture avionics and mission systems upgrades",
                "Performance-based logistics and global fleet sustainment",
            ],
        },
        "rotary_mission_systems": {
            "name": "Rotary Wing & Mission Systems (C6ISR)",
            "keywords": [
                "helicopter", "rotary wing", "Sikorsky", "Black Hawk", "CH-53K", "C2",
                "C4ISR", "C6ISR", "Aegis", "combat system", "radar", "JADC2",
                "command and control", "naval", "electronic warfare",
            ],
            "summary": (
                "Lockheed Martin Rotary and Mission Systems delivers Sikorsky rotorcraft, the "
                "Aegis combat system, radars, and C6ISR solutions that connect sensors and "
                "shooters across domains."
            ),
            "highlights": [
                "Sikorsky Black Hawk and CH-53K production and sustainment",
                "Aegis combat system integration and modernization",
                "Ground- and ship-based radar systems",
                "Joint All-Domain Command and Control (JADC2) integration",
                "Electronic warfare and ISR mission systems",
                "Training and simulation for aircrew and operators",
            ],
        },
        "space_systems": {
            "name": "Space Systems & Missile Warning",
            "keywords": [
                "space", "satellite", "GPS", "OPIR", "missile warning", "missile tracking",
                "SDA", "Space Force", "SSC", "Orion", "strategic", "Trident", "PNT",
                "resilient", "ground system",
            ],
            "summary": (
                "Lockheed Martin Space builds national security satellites, missile warning and "
                "tracking constellations, strategic missiles, and human spaceflight systems."
            ),
            "highlights": [
                "GPS III/IIIF navigation satellites and ground integration",
                "Next-Gen OPIR missile warning satellites",
                "Proliferated LEO tracking and transport layer satellites",
                "Strategic deterrence systems (Trident II D5)",
                "Resilient, cyber-hardened satellite architectures",
                "Satellite ground systems and mission operations",
            ],
        },
        "digital_engineering": {
            "name": "Digital Engineering & Open Architecture",
            "keywords": [
                "digital engineering", "digital twin", "digital thread", "MBSE", "SysML",
                "MOSA", "open architecture", "model-based", "systems engineering",
                "requirements", "integration", "DevSecOps", "software",
            ],
            "summary": (
                "Lockheed Martin applies model-based systems engineering, digital twins, and a "
                "Modular Open Systems Approach (MOSA) across programs to speed upgrades, cut "
                "integration risk, and lower lifecycle cost."
            ),
            "highlights": [
                "Enterprise digital thread from requirements to production and sustainment",
                "Digital twins for design trades, production, and predictive maintenance",
                "MBSE with SysML across major program baselines",
                "MOSA architectures enabling rapid third-party capability insertion",
                "Software factories and DevSecOps pipelines for embedded and mission software",
                "Systems integration labs and hardware-in-the-loop testing",
            ],
        },
        "cyber_mission_assurance": {
            "name": "Cyber & Mission Assurance",
            "keywords": [
                "cybersecurity", "cyber", "RMF", "ATO", "zero trust", "CMMC", "NIST",
                "mission assurance", "supply chain security", "cyber resilience",
                "weapon system cyber", "STIG",
            ],
            "summary": (
                "Lockheed Martin protects weapon systems, networks, and supply chains with "
                "cyber-resilient design, RMF/ATO support, and threat-informed mission assurance."
            ),
            "highlights": [
                "Weapon system cyber resiliency built in from design",
                "RMF lifecycle support through ATO and continuous monitoring",
                "Zero Trust architecture for classified and unclassified environments",
                "Supply chain risk management and CMMC flow-down to suppliers",
                "Threat-informed red teaming and cyber test",
                "Cyber Kill Chain-based threat intelligence methodology",
            ],
        },
        "sustainment_te": {
            "name": "Sustainment, Test & Evaluation",
            "keywords": [
                "sustainment", "logistics", "PBL", "depot", "readiness", "spares",
                "test and evaluation", "T&E", "DT&E", "OT&E", "flight test", "TEMP",
                "modeling", "simulation", "training",
            ],
            "summary": (
                "Lockheed Martin sustains fleets worldwide through performance-based logistics "
                "and supports developmental and operational test from planning through data analysis."
            ),
            "highlights": [
                "Performance-based logistics tied to readiness outcomes",
                "Depot partnerships and global spares management",
                "Predictive maintenance using fleet data analytics",
                "Flight and live-fire test planning and execution support",
                "Modeling, simulation, and wargaming for operational analysis",
                "Data-driven readiness dashboards for program offices",
            ],
        },
    },
    "naics_profiles": {
        "missiles_space_vehicles": {
            "label": "Missiles & Space Vehicles",
            "codes": ["336414", "336415", "336419"],
            "description": "Guided missiles, space vehicles, propulsion units and parts",
        },
        "aircraft": {
            "label": "Aircraft & Rotorcraft",
            "codes": ["336411", "336413"],
            "description": "Aircraft manufacturing, aircraft parts and auxiliary equipment",
        },
        "mission_systems": {
            "label": "Mission Systems & Sensors",
            "codes": ["334511", "334220", "541512"],
            "description": "Radar/navigation/guidance instruments, comms equipment, C2 software",
        },
        "engineering_rnd": {
            "label": "Engineering & R&D",
            "codes": ["541330", "541715"],
            "description": "Engineering services, R&D in physical/engineering sciences",
        },
        "sustainment_training": {
            "label": "Sustainment & Training",
            "codes": ["488190", "333318", "541330"],
            "description": "Aircraft support services, simulators, logistics engineering",
        },
    },
    # SAM.gov public keys have a very low daily request limit, and SAM's API
    # only accepts one NAICS per request. Cap SAM lookups to these high-signal
    # codes (engineering services, mission-systems software, navigation/guidance).
    "sam_naics": ["541330", "541512", "334511"],
}


NOU_SYSTEMS = {
    "name": "NOU Systems",
    "location": "Huntsville, AL",
    "disclaimer": "Demo — placeholder capability data",
    "bd_context": """
NOU Systems is a small defense contractor headquartered in Huntsville, AL.
Core competencies:
- Systems Engineering & MBSE (SysML, DOORS NG, Cameo)
- Modeling & Simulation (LVC, HLA/DIS, AFSIM, physics-based)
- Cybersecurity & RMF (NIST, DISA STIG, ATO support, Zero Trust)
- Digital Engineering (digital twins, digital thread, MOSA)
- Test & Evaluation (TEMP, DT&E/OT&E support, data analysis)

Typical contracts: $1M–$50M, 3–5 year PoP, prime or major sub
Target agencies: Army (RDECOM/AFC/PEO), Air Force (AFLCMC, AFRL), MDA, DARPA
Strong Huntsville presence; can support Redstone Arsenal programs
Small business — eligible for SBA, 8(a), WOSB set-asides
""",
    "why_us_guidance": (
        "small business agility, deep Huntsville/Redstone Arsenal presence, relevant "
        "certifications, and commitment to mission success"
    ),
    "capabilities": {
        "systems_engineering": {
            "name": "Systems Engineering",
            "keywords": [
                "systems engineering", "SE", "MBSE", "requirements management",
                "architecture", "systems integration", "V&V", "verification",
                "validation", "interface control", "ICD", "ConOps", "SRR", "PDR", "CDR",
            ],
            "summary": (
                "NOU Systems provides full-lifecycle systems engineering support using "
                "Model-Based Systems Engineering (MBSE) methodologies. We deliver rigorous "
                "requirements management, system architecture development, interface definition, "
                "and verification & validation planning for complex DoD programs."
            ),
            "highlights": [
                "SysML/UML model development using Cameo and DOORS NG",
                "Requirements decomposition from mission-level to component-level",
                "Interface Control Document (ICD) development and management",
                "Systems Integration Laboratory (SIL) design and operation",
                "Technical baseline management through all milestone reviews",
                "Digital Thread integration connecting requirements to test results",
            ],
        },
        "modeling_simulation": {
            "name": "Modeling & Simulation",
            "keywords": [
                "modeling", "simulation", "M&S", "LVC", "constructive", "HLA", "DIS",
                "live virtual constructive", "wargaming", "training", "JTLS", "AFSIM",
                "physics-based", "agent-based", "simulation environment",
            ],
            "summary": (
                "NOU Systems designs and develops high-fidelity modeling & simulation "
                "environments for DoD test, training, and analysis. Our M&S capabilities "
                "span physics-based engagement simulations, constructive wargaming environments, "
                "and Live-Virtual-Constructive (LVC) federation architectures."
            ),
            "highlights": [
                "LVC federation design using HLA/DIS standards",
                "Physics-based sensor and RF environment modeling",
                "AFSIM scenario development for air and missile defense analysis",
                "Real-time hardware-in-the-loop (HiL) integration",
                "Simulation environment accreditation support (VV&A)",
                "Distributed simulation infrastructure on AWS GovCloud and on-prem",
            ],
        },
        "cybersecurity": {
            "name": "Cybersecurity & RMF",
            "keywords": [
                "cybersecurity", "RMF", "risk management framework", "NIST", "DISA",
                "STIG", "ATO", "authorization to operate", "vulnerability", "pen test",
                "zero trust", "CMMC", "DoD cyber", "IA", "information assurance",
                "SIEM", "threat hunting", "DevSecOps",
            ],
            "summary": (
                "NOU Systems delivers end-to-end cybersecurity support for DoD programs, "
                "from NIST RMF package development through ATO and continuous monitoring. "
                "Our team holds active clearances and relevant certifications (CISSP, CEH, "
                "Security+) to support classified and unclassified environments."
            ),
            "highlights": [
                "Full RMF lifecycle: Categorize, Select, Implement, Assess, Authorize, Monitor",
                "STIG implementation and compliance scanning (ACAS, SCAP)",
                "System Security Plan (SSP) and POAM development",
                "Zero Trust Architecture (ZTA) design per DoD ZT Reference Architecture",
                "Penetration testing and red team exercises on classified networks",
                "DevSecOps pipeline integration with automated security scanning",
            ],
        },
        "digital_engineering": {
            "name": "Digital Engineering",
            "keywords": [
                "digital engineering", "DE", "digital twin", "digital thread",
                "model-based", "authoritative source of truth", "MOSA", "open architecture",
                "data management", "PLM", "digital transformation",
            ],
            "summary": (
                "NOU Systems supports DoD digital engineering transformation initiatives "
                "by establishing authoritative sources of truth, implementing digital thread "
                "strategies, and creating digital twins for complex weapon systems."
            ),
            "highlights": [
                "Digital Engineering Strategy development per OSD DE Strategy",
                "Authoritative Source of Truth (ASoT) framework implementation",
                "Digital Twin development for predictive maintenance and readiness",
                "Model-Based Definition (MBD) and 3D annotated technical data packages",
                "Modular Open Systems Approach (MOSA) architecture design",
                "Tool integration across DOORS, Cameo, JIRA, Confluence, and CI/CD pipelines",
            ],
        },
        "test_evaluation": {
            "name": "Test & Evaluation",
            "keywords": [
                "test and evaluation", "T&E", "DT&E", "OT&E", "TEMP", "test planning",
                "developmental test", "operational test", "ATEC", "AFOTEC", "NAVAIR",
                "live fire", "range", "instrumentation", "data analysis",
            ],
            "summary": (
                "NOU Systems provides comprehensive Test & Evaluation support from TEMP "
                "development through execution and post-test data analysis. We support "
                "DT&E and OT&E across Army, Navy, and Air Force test ranges."
            ),
            "highlights": [
                "Test & Evaluation Master Plan (TEMP) development",
                "Test procedure design and safety review documentation",
                "Range instrumentation and telemetry data collection",
                "Post-test data reduction and statistical analysis",
                "Independent Evaluation support for MDAPs",
                "Automated test reporting dashboards and traceability matrices",
            ],
        },
    },
    "naics_profiles": {
        "systems_engineering": {
            "label": "Systems Engineering",
            "codes": ["541330", "541990", "541611"],
            "description": "Engineering services, technical consulting, management consulting",
        },
        "modeling_simulation": {
            "label": "Modeling & Simulation",
            "codes": ["541512", "541519", "541715"],
            "description": "Computer systems design, R&D in engineering sciences",
        },
        "cybersecurity": {
            "label": "Cybersecurity",
            "codes": ["541512", "541513", "541519"],
            "description": "Computer systems design, network/data security services",
        },
        "digital_engineering": {
            "label": "Digital Engineering",
            "codes": ["541512", "541330", "541715"],
            "description": "MBSE, digital twin, model-based definition",
        },
        "test_evaluation": {
            "label": "Test & Evaluation",
            "codes": ["541380", "541990", "334511"],
            "description": "Testing laboratories, navigation/guidance instruments",
        },
    },
}


BUILT_IN_PROFILES = {
    "lockheed_martin": LOCKHEED_MARTIN,
    "nou_systems": NOU_SYSTEMS,
}

DEFAULT_PROFILE_ID = "lockheed_martin"
PROFILES_DIR = Path(os.getenv("COMPANY_PROFILES_DIR") or Path(__file__).resolve().parent / "profiles")
_ACTIVE_FILE = "_active.json"
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]{0,59}$")  # never matches the "_active" marker file
_NAICS_RE = re.compile(r"^\d{6}$")
MAX_SAM_NAICS = 3  # SAM.gov public keys allow very few requests a day; one request per code


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:60]


def _custom_path(profile_id: str) -> Path:
    if not _ID_RE.match(profile_id):
        raise ValueError(f"Invalid profile id: {profile_id!r}")
    return PROFILES_DIR / f"{profile_id}.json"


def _write_json(path: Path, data: dict) -> None:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


def _custom_ids() -> list[str]:
    if not PROFILES_DIR.is_dir():
        return []
    return sorted(p.stem for p in PROFILES_DIR.glob("*.json") if _ID_RE.match(p.stem))


def list_profiles() -> list[dict]:
    """Every profile, built-in or saved: [{"id", "name", "built_in", "custom"}]."""
    ids = list(BUILT_IN_PROFILES) + [i for i in _custom_ids() if i not in BUILT_IN_PROFILES]
    return [
        {
            "id": pid,
            "name": get_profile(pid)["name"],
            "built_in": pid in BUILT_IN_PROFILES,
            "custom": pid in _custom_ids(),
        }
        for pid in ids
    ]


def get_profile(profile_id: str) -> dict:
    path = _custom_path(profile_id)
    if path.is_file():
        return json.loads(path.read_text())
    if profile_id in BUILT_IN_PROFILES:
        return BUILT_IN_PROFILES[profile_id]
    raise KeyError(profile_id)


def active_profile_id() -> str:
    active_file = PROFILES_DIR / _ACTIVE_FILE
    chosen = None
    if active_file.is_file():
        chosen = json.loads(active_file.read_text()).get("id")
    chosen = chosen or os.getenv("COMPANY_PROFILE", DEFAULT_PROFILE_ID).strip().lower()
    try:
        get_profile(chosen)
    except (KeyError, ValueError):
        return DEFAULT_PROFILE_ID
    return chosen


def get_active() -> dict:
    """The active company profile. Read on every call so a switch on the setup page applies at once."""
    return get_profile(active_profile_id())


def set_active(profile_id: str) -> None:
    get_profile(profile_id)  # raises KeyError if unknown
    _write_json(PROFILES_DIR / _ACTIVE_FILE, {"id": profile_id})


def _clean_list(values, sep=",") -> list[str]:
    if isinstance(values, str):
        values = values.split("\n" if sep == "\n" else sep)
    return [str(v).strip() for v in values or [] if str(v).strip()]


def _keyed(items, key_field: str) -> dict:
    """Store list items under slug keys, the shape the agents iterate over."""
    out = {}
    for item in items:
        key = slugify(item[key_field]) or "item"
        base, n = key, 2
        while key in out:
            key, n = f"{base}_{n}", n + 1
        out[key] = item
    return out


def normalize_profile(data: dict) -> dict:
    """Validate a profile from the setup page and return it in the stored shape. Raises ValueError."""
    errors = []
    name = str(data.get("name", "")).strip()
    if not name:
        errors.append("Company name is required.")

    raw_caps = data.get("capabilities") or []
    if isinstance(raw_caps, dict):
        raw_caps = list(raw_caps.values())
    capabilities = []
    for cap in raw_caps:
        cap_name = str(cap.get("name", "")).strip()
        summary = str(cap.get("summary", "")).strip()
        if not cap_name and not summary:
            continue
        if not cap_name or not summary:
            errors.append(f"Capability \"{cap_name or summary[:30]}\" needs both a name and a summary.")
        capabilities.append({
            "name": cap_name,
            "summary": summary,
            "highlights": _clean_list(cap.get("highlights"), "\n"),
            "keywords": _clean_list(cap.get("keywords")),
        })
    if not capabilities:
        errors.append("Add at least one capability.")

    raw_areas = data.get("naics_profiles") or []
    if isinstance(raw_areas, dict):
        raw_areas = list(raw_areas.values())
    areas = []
    for area in raw_areas:
        label = str(area.get("label", "")).strip()
        codes = _clean_list(area.get("codes"))
        if not label and not codes:
            continue
        bad = [c for c in codes if not _NAICS_RE.match(c)]
        if not label or not codes:
            errors.append(f"Focus area \"{label or ', '.join(codes)}\" needs a name and at least one NAICS code.")
        if bad:
            errors.append(f"NAICS codes must be 6 digits: {', '.join(bad)}")
        areas.append({"label": label, "codes": codes, "description": str(area.get("description", "")).strip()})
    if not areas:
        errors.append("Add at least one focus area with NAICS codes.")

    sam_naics = _clean_list(data.get("sam_naics"))
    if len(sam_naics) > MAX_SAM_NAICS:
        errors.append(f"Pick at most {MAX_SAM_NAICS} NAICS codes for SAM.gov.")
    if any(not _NAICS_RE.match(c) for c in sam_naics):
        errors.append("SAM.gov NAICS codes must be 6 digits.")

    if errors:
        raise ValueError(" ".join(errors))
    return {
        "name": name,
        "location": str(data.get("location", "")).strip(),
        "disclaimer": str(data.get("disclaimer", "")).strip(),
        "bd_context": str(data.get("bd_context", "")).strip() or f"{name} is a defense contractor.",
        "why_us_guidance": str(data.get("why_us_guidance", "")).strip()
        or "relevant experience, technical depth, and commitment to mission success",
        "capabilities": _keyed(capabilities, "name"),
        "naics_profiles": _keyed(areas, "label"),
        "sam_naics": sam_naics,
    }


def save_profile(data: dict, profile_id: str | None = None) -> str:
    """Validate and save a profile; returns its id. A built-in id saves a local replacement."""
    profile = normalize_profile(data)
    profile_id = profile_id or slugify(profile["name"])
    _write_json(_custom_path(profile_id), profile)
    return profile_id


def delete_profile(profile_id: str) -> None:
    """Delete a saved profile. For a built-in id this restores the original."""
    path = _custom_path(profile_id)
    if not path.is_file():
        raise KeyError(profile_id)
    path.unlink()
