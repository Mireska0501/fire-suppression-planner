"""Total-flooding agent quantity sizing (NFPA 2001 / ISO 14520 formula).

    W = (V / S) * (C / (100 - C))

where W is agent mass (kg), V is the enclosure volume (m3), S is the
agent specific volume (m3/kg) at the design temperature, and C is the
design concentration in percent by volume.

This is the standard total-flooding formula. It is a screening /
study calculation: a real design also needs the hazard-specific
design concentration, temperature/altitude correction per the
manufacturer, flooding-factor / safety-factor practice in the
applicable standard edition, and approval by a licensed
fire-protection engineer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .agents import Agent
from .room import Room

# Effective leakage velocity used ONLY for the approximate hold-time
# screening estimate (see hold_time_s). Labelled assumption: air leaks
# through the effective leakage area at roughly this speed under the
# small pressure difference that exists during the hold period.
_LEAK_VELOCITY_M_PER_S = 0.25


@dataclass(frozen=True)
class SizingResult:
    agent: Agent
    room: Room
    design_concentration_pct: float
    specific_volume_m3_per_kg: float
    agent_mass_kg: float
    cylinder_kg: float
    cylinders: int
    discharge_time_s: float
    hold_time_s: float | None  # None when no leakage area is given

    def as_dict(self) -> dict:
        return {
            "agent": self.agent.key,
            "agent_name": self.agent.display_name,
            "room": {
                "length_m": self.room.length_m,
                "width_m": self.room.width_m,
                "height_m": self.room.height_m,
                "volume_m3": round(self.room.volume_m3, 2),
                "floor_area_m2": round(self.room.floor_area_m2, 2),
                "openings_m2": self.room.openings_m2,
                "ela_m2": self.room.effective_leakage_area_m2,
                "occupied": self.room.occupied,
                "temperature_c": self.room.temperature_c,
                "pressure_kpa": self.room.pressure_kpa,
            },
            "design_concentration_pct": self.design_concentration_pct,
            "specific_volume_m3_per_kg": round(self.specific_volume_m3_per_kg, 5),
            "agent_mass_kg": round(self.agent_mass_kg, 2),
            "cylinder_kg": self.cylinder_kg,
            "cylinders": self.cylinders,
            "discharge_time_s": self.discharge_time_s,
            "hold_time_s": (round(self.hold_time_s, 1)
                           if self.hold_time_s is not None else None),
        }


def agent_mass_kg(volume_m3: float, specific_volume_m3_per_kg: float,
                  concentration_pct: float) -> float:
    """NFPA 2001 / ISO 14520 total-flooding formula."""
    if volume_m3 <= 0:
        raise ValueError("volume_m3 must be positive")
    if specific_volume_m3_per_kg <= 0:
        raise ValueError("specific_volume_m3_per_kg must be positive")
    if not 0 < concentration_pct < 100:
        raise ValueError("concentration_pct must be between 0 and 100")
    return (volume_m3 / specific_volume_m3_per_kg) * (
        concentration_pct / (100.0 - concentration_pct))


def hold_time_s(room: Room, design_concentration_pct: float,
                minimum_concentration_pct: float) -> float | None:
    """Approximate hold time — SCREENING ESTIMATE ONLY.

    Models the concentration decaying exponentially as agent leaks out
    through the effective leakage area:
        C(t) = C_design * exp(-k t),  k = Q_leak / V,
        Q_leak = ELA * 0.25 m/s (labelled assumption, see module doc).
    Returns the time for the concentration to fall to
    ``minimum_concentration_pct``, or None when there is no leakage
    area (no decay in this model). This is NOT the NFPA 2001 door-fan /
    enclosure-integrity hold-time calculation — a real design needs a
    room-integrity (door-fan) test.
    """
    ela = room.effective_leakage_area_m2
    if ela <= 0:
        return None
    if minimum_concentration_pct >= design_concentration_pct:
        return 0.0
    leak_flow_m3_per_s = ela * _LEAK_VELOCITY_M_PER_S
    k_per_s = leak_flow_m3_per_s / room.volume_m3
    return -math.log(minimum_concentration_pct
                     / design_concentration_pct) / k_per_s


def size_system(agent: Agent, room: Room,
                concentration_pct: float | None = None,
                cylinder_kg: float | None = None,
                discharge_time_s: float | None = None) -> SizingResult:
    """Size a total-flooding system for one room and one agent."""
    concentration = (agent.design_concentration_default_pct
                     if concentration_pct is None else concentration_pct)
    if not (agent.design_concentration_min_pct - 1e-9
            <= concentration
            <= agent.design_concentration_max_pct + 1e-9):
        raise ValueError(
            f"concentration {concentration}% is outside the example range "
            f"{agent.design_concentration_min_pct}-"
            f"{agent.design_concentration_max_pct}% for {agent.key}; "
            "confirm the correct design concentration for the hazard")
    specific_volume = agent.specific_volume_at(room.temperature_c,
                                               room.pressure_kpa)
    mass = agent_mass_kg(room.volume_m3, specific_volume, concentration)
    cyl_kg = agent.default_cylinder_kg if cylinder_kg is None else cylinder_kg
    if cyl_kg <= 0:
        raise ValueError("cylinder_kg must be positive")
    cylinders = math.ceil(mass / cyl_kg)
    discharge = (agent.discharge_time_limit_s if discharge_time_s is None
                 else discharge_time_s)
    if discharge <= 0:
        raise ValueError("discharge_time_s must be positive")
    hold = hold_time_s(room, concentration,
                       agent.minimum_extinguishing_concentration_pct)
    return SizingResult(agent=agent, room=room,
                        design_concentration_pct=concentration,
                        specific_volume_m3_per_kg=specific_volume,
                        agent_mass_kg=mass, cylinder_kg=cyl_kg,
                        cylinders=cylinders, discharge_time_s=discharge,
                        hold_time_s=hold)
