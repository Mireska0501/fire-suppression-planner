"""Safety checks on a sized system — flags, not approvals.

A clean result here does NOT mean the design is safe or compliant.
It means none of the (deliberately simple) screening rules fired.
"""

from __future__ import annotations

from dataclasses import dataclass

from .sizing import SizingResult

# Screening thresholds. These are rules of thumb for flagging a
# design for review by a licensed fire-protection engineer.
_MAX_OPENINGS_FRACTION_OF_FLOOR = 0.01  # openings > 1% of floor area
_MIN_HOLD_TIME_S = 600  # 10 minutes — NFPA 2001 hold-time requirement
_MAX_DISCHARGE_OVERRUN = 0.0  # any discharge over the agent limit flags


@dataclass(frozen=True)
class SafetyCheck:
    level: str  # "critical", "warning", or "ok"
    code: str
    message: str


def run_safety_checks(result: SizingResult) -> list[SafetyCheck]:
    """Run screening safety checks on a sizing result."""
    checks: list[SafetyCheck] = []
    agent = result.agent
    room = result.room

    if agent.family == "co2" and room.occupied:
        checks.append(SafetyCheck(
            "critical", "co2_occupied",
            "CO2 at design concentration is LETHAL. This room is marked "
            "occupied: do not use CO2 total flooding here without the "
            "safeguards in NFPA 12 / ISO 6183 — pre-discharge alarm, "
            "time delay, evacuation, and lock-off. Review by a licensed "
            "fire-protection engineer is mandatory."))
    if agent.family == "co2" and not room.occupied:
        checks.append(SafetyCheck(
            "warning", "co2_unoccupied",
            "CO2 is lethal at design concentration even in unoccupied "
            "spaces: pre-discharge alarm and time delay are required, "
            "and entry must be controlled. " + agent.occupied_space_note))

    if room.openings_fraction_of_floor > _MAX_OPENINGS_FRACTION_OF_FLOOR:
        checks.append(SafetyCheck(
            "warning", "openings_too_large",
            f"Unclosable openings ({room.openings_m2:.2f} m2) are "
            f"{room.openings_fraction_of_floor:.1%} of the floor area "
            "(screening limit 1%). Agent will leak out fast and the "
            "hold time will suffer — seal openings or prove the "
            "enclosure with a room-integrity (door-fan) test."))

    if result.discharge_time_s > (agent.discharge_time_limit_s
                                  + _MAX_DISCHARGE_OVERRUN):
        checks.append(SafetyCheck(
            "warning", "discharge_too_slow",
            f"Discharge time {result.discharge_time_s:.0f} s exceeds the "
            f"{agent.display_name} limit of "
            f"{agent.discharge_time_limit_s:.0f} s — redesign the pipe "
            "network / nozzles."))

    if result.hold_time_s is not None and result.hold_time_s < _MIN_HOLD_TIME_S:
        checks.append(SafetyCheck(
            "warning", "hold_time_short",
            f"Estimated hold time is {result.hold_time_s:.0f} s, below "
            f"the {_MIN_HOLD_TIME_S:.0f} s screening minimum. This is a "
            "rough leakage estimate only — confirm with a door-fan "
            "room-integrity test."))

    if result.design_concentration_pct > agent.design_concentration_max_pct:
        checks.append(SafetyCheck(
            "warning", "concentration_above_range",
            "Design concentration is above the example range for this "
            "agent — confirm it against the standard for the hazard."))

    if not checks:
        checks.append(SafetyCheck(
            "ok", "no_flags",
            "No screening flags raised. This is not an approval — the "
            "design still needs review by a licensed fire-protection "
            "engineer."))
    return checks
