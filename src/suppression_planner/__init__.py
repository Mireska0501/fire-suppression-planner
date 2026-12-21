"""Fire Suppression Planner — clean-agent / CO2 total-flooding sizing aid.

Design aid / study tool only. Not certified fire-protection engineering.
See README.md for the safety and limitations notice.
"""

from .agents import Agent, load_agents
from .room import Room
from .safety import SafetyCheck, run_safety_checks
from .sizing import SizingResult, size_system

__all__ = [
    "Agent",
    "Room",
    "SafetyCheck",
    "SizingResult",
    "load_agents",
    "run_safety_checks",
    "size_system",
]

__version__ = "0.1.0"
