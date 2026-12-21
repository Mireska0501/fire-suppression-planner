"""Agent property data.

Values live in ``data/agents.yaml`` and are EXAMPLE / TYPICAL values —
see the header of that file. This module loads them with a small
standard-library YAML-subset parser (nested mappings and scalar
values only), so the runtime has no third-party dependencies.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Agent:
    key: str
    display_name: str
    family: str  # "co2" or "clean_agent"
    specific_volume_m3_per_kg: float
    reference_temperature_c: float
    design_concentration_default_pct: float
    design_concentration_min_pct: float
    design_concentration_max_pct: float
    minimum_extinguishing_concentration_pct: float
    discharge_time_limit_s: float
    default_cylinder_kg: float
    occupied_space_note: str

    def specific_volume_at(self, temperature_c: float,
                           pressure_kpa: float = 101.325) -> float:
        """Specific volume corrected for temperature and pressure.

        Ideal-gas correction: S(T, P) = S_ref * (T / T_ref) * (P_ref / P),
        temperatures in kelvin. Approximate — the manufacturer's tables
        govern for a real design.
        """
        t_k = temperature_c + 273.15
        t_ref_k = self.reference_temperature_c + 273.15
        return (self.specific_volume_m3_per_kg
                * (t_k / t_ref_k) * (101.325 / pressure_kpa))


def _parse_scalar(text: str):
    text = text.strip()
    if text.startswith('"') and text.endswith('"'):
        return text[1:-1]
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    low = text.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def _parse_simple_yaml(path: str) -> dict:
    """Parse the nested-mapping subset of YAML used by agents.yaml.

    Supports ``key: value`` and ``key:`` with deeper-indented children.
    Comments (``#``) and blank lines are ignored. Raises ValueError on
    anything outside that subset.
    """
    root: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root)]
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            indent = len(line) - len(line.lstrip(" "))
            if "\t" in line[:indent]:
                raise ValueError(f"{path}:{lineno}: tabs are not supported")
            if ":" not in line:
                raise ValueError(f"{path}:{lineno}: expected 'key: value'")
            key, _, value = line.strip().partition(":")
            key = key.strip()
            value = value.strip()
            while stack and indent <= stack[-1][0]:
                stack.pop()
            parent = stack[-1][1]
            if value == "":
                child: dict = {}
                parent[key] = child
                stack.append((indent, child))
            else:
                parent[key] = _parse_scalar(value)
    return root


def load_agents(path: str | None = None) -> dict[str, Agent]:
    """Load agent data from agents.yaml (default: package data file)."""
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "..", "..",
                            "data", "agents.yaml")
        path = os.path.normpath(path)
    data = _parse_simple_yaml(path)
    agents: dict[str, Agent] = {}
    for key, raw in data.get("agents", {}).items():
        agents[key] = Agent(key=key, **raw)
    if not agents:
        raise ValueError(f"no agents found in {path}")
    return agents
