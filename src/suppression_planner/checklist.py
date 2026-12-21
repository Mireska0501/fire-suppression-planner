"""Data-centre suppression + detection audit checklist (template).

A walk-through template for a human auditor. It does not read live
sensors, alarm panels, or building systems — record what you observe
on site. Adapt the items to the site and the applicable standard.
"""

from __future__ import annotations

from datetime import date

SECTIONS: list[tuple[str, list[str]]] = [
    ("Detection — smoke / heat detectors", [
        "Detector coverage matches the approved layout (no gaps, no detectors blocked by racks / cable trays)",
        "Smoke detectors clean and in date; heat detectors correct type / rating for the area",
        "Detection loop healthy — no faults, no isolated / disabled devices on the panel",
        "Detector addresses on the panel match the as-built drawings",
        "Beam / aspirating detection (if fitted) airflow and sensitivity within spec",
    ]),
    ("Alarm panel & notification", [
        "Panel shows no fault / trouble; batteries and charger within spec, battery date recorded",
        "Pre-discharge alarm, sounder and visual warning devices tested and audible / visible in the hall",
        "Abort / manual release stations present, labelled, and unobstructed",
        "Panel event log reviewed — no unexplained alarms or repeated false alarms",
    ]),
    ("Suppression — cylinders & agent", [
        "Cylinder pressure gauges in the green band; no cylinder past its service / hydro-test date",
        "Cylinder service tags current; manifold, hoses and check valves in good condition",
        "Agent quantity on site matches the design calculation (see sizing output)",
        "Nozzles clear, correctly aimed, and not obstructed by new equipment",
        "Discharge pipework supported, labelled, and free of damage / corrosion",
    ]),
    ("Room integrity & enclosure", [
        "Room integrity (door-fan) test in date and passed; result recorded",
        "Doors self-close and seal; dampers close on alarm",
        "Cable / pipe penetrations sealed; no new unsealed openings since the last test",
        "Ceiling and raised-floor voids inspected — no missing tiles or open voids",
    ]),
    ("CO2 safety (CO2 systems only)", [
        "Pre-discharge time delay set and tested; warning signs at every entrance",
        "Lock-off / inhibit procedure posted and understood by site staff",
        "No normally occupied use of the protected space without the NFPA 12 / ISO 6183 safeguards",
        "Post-discharge ventilation / purge procedure available and tested",
    ]),
    ("Documentation & handover", [
        "As-built drawings, design concentration and agent quantity records available on site",
        "Maintenance contract and last service report on file; next service date scheduled",
        "Staff training records current; emergency procedure posted at the entrance",
    ]),
]


def generate_checklist(site: str, when: str | None = None) -> str:
    """Render the audit checklist as Markdown."""
    when = when or date.today().isoformat()
    lines = [
        "# Data-Centre Fire Suppression & Detection Audit Checklist",
        "",
        f"- Site: {site}",
        f"- Date: {when}",
        "- Auditor: —",
        "",
        "> Template only. Tick items during a physical walk-through. "
        "This checklist does not read live sensors, alarm panels, or "
        "building systems — record what you observe on site, and have "
        "the completed audit reviewed by a licensed fire-protection "
        "engineer.",
        "",
    ]
    for title, items in SECTIONS:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| Done | Item | Notes |")
        lines.append("| --- | --- | --- |")
        for item in items:
            lines.append(f"| [ ] | {item} |  |")
        lines.append("")
    return "\n".join(lines)
