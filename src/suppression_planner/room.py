"""Room / protected-zone model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Room:
    """A protected enclosure (room / zone) to be flooded with agent.

    All lengths in metres. ``openings_m2`` is the total area of
    unclosable openings in the enclosure; ``ela_m2`` is the effective
    leakage area used for the (approximate) hold-time estimate — if not
    given it defaults to the openings area. ``occupied`` means people
    are normally present in the room.
    """

    length_m: float
    width_m: float
    height_m: float
    openings_m2: float = 0.0
    ela_m2: float | None = None
    occupied: bool = False
    temperature_c: float = 20.0
    pressure_kpa: float = 101.325

    def __post_init__(self) -> None:
        if self.length_m <= 0 or self.width_m <= 0 or self.height_m <= 0:
            raise ValueError("room dimensions must be positive")
        if self.openings_m2 < 0:
            raise ValueError("openings_m2 must not be negative")
        if self.ela_m2 is not None and self.ela_m2 < 0:
            raise ValueError("ela_m2 must not be negative")
        if self.pressure_kpa <= 0:
            raise ValueError("pressure_kpa must be positive")
        if self.temperature_c <= -273.15:
            raise ValueError("temperature_c must be above absolute zero")

    @property
    def floor_area_m2(self) -> float:
        return self.length_m * self.width_m

    @property
    def volume_m3(self) -> float:
        """Gross enclosure volume (no deduction for equipment)."""
        return self.length_m * self.width_m * self.height_m

    @property
    def effective_leakage_area_m2(self) -> float:
        return self.openings_m2 if self.ela_m2 is None else self.ela_m2

    @property
    def openings_fraction_of_floor(self) -> float:
        return self.openings_m2 / self.floor_area_m2
