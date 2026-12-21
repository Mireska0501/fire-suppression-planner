"""Tests for fire-suppression-planner.

Formula values below were computed by hand (independent arithmetic,
shown in the comments) — not by calling the code under test and
copying its output.
"""

import json
import math
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from suppression_planner import load_agents, run_safety_checks, size_system  # noqa: E402
from suppression_planner.agents import Agent  # noqa: E402
from suppression_planner.checklist import SECTIONS, generate_checklist  # noqa: E402
from suppression_planner.cli import main  # noqa: E402
from suppression_planner.room import Room  # noqa: E402
from suppression_planner.sizing import agent_mass_kg, hold_time_s  # noqa: E402

AGENTS = load_agents()
CO2 = AGENTS["co2"]
FK = AGENTS["fk-5-1-12"]
HFC = AGENTS["hfc-227ea"]


def room_240() -> Room:
    return Room(length_m=10, width_m=8, height_m=3)


# --- formula, hand-computed -------------------------------------------

def test_formula_co2_hand_computed():
    # V=240, S=0.56, C=34: (240/0.56) * (34/66) = 428.571 * 0.51515 = 220.78
    assert agent_mass_kg(240, 0.56, 34) == pytest.approx(220.78, abs=0.01)


def test_formula_fk_hand_computed():
    # V=240, S=0.0719, C=5.6: (240/0.0719) * (5.6/94.4) = 3337.97 * 0.05932 = 198.02
    assert agent_mass_kg(240, 0.0719, 5.6) == pytest.approx(198.02, abs=0.01)


def test_formula_hfc_hand_computed():
    # V=100, S=0.1373, C=7: (100/0.1373) * (7/93) = 728.33 * 0.07527 = 54.82
    assert agent_mass_kg(100, 0.1373, 7) == pytest.approx(54.82, abs=0.01)


def test_formula_invalid_inputs():
    with pytest.raises(ValueError):
        agent_mass_kg(0, 0.56, 34)
    with pytest.raises(ValueError):
        agent_mass_kg(240, 0, 34)
    with pytest.raises(ValueError):
        agent_mass_kg(240, 0.56, 100)
    with pytest.raises(ValueError):
        agent_mass_kg(240, 0.56, 0)


def test_formula_scales_with_volume_and_concentration():
    base = agent_mass_kg(240, 0.56, 34)
    assert agent_mass_kg(480, 0.56, 34) == pytest.approx(2 * base)
    assert agent_mass_kg(240, 0.56, 50) > base  # higher concentration, more agent


# --- room --------------------------------------------------------------

def test_room_volume_and_floor():
    r = room_240()
    assert r.volume_m3 == 240
    assert r.floor_area_m2 == 80


def test_room_rejects_bad_dimensions():
    with pytest.raises(ValueError):
        Room(length_m=0, width_m=8, height_m=3)
    with pytest.raises(ValueError):
        Room(length_m=10, width_m=8, height_m=3, openings_m2=-1)


# --- agent data / temperature correction -------------------------------

def test_agents_loaded():
    assert set(AGENTS) == {"co2", "fk-5-1-12", "hfc-227ea"}
    assert CO2.family == "co2"
    assert FK.family == "clean_agent"


def test_specific_volume_temperature_correction():
    # CO2 S=0.56 at 21 C; at 30 C: 0.56 * 303.15/294.15 = 0.5771
    assert CO2.specific_volume_at(30) == pytest.approx(0.5771, abs=0.0005)
    assert CO2.specific_volume_at(21) == pytest.approx(0.56, abs=1e-9)
    # Warmer air -> larger specific volume -> less agent mass needed
    assert size_system(CO2, Room(10, 8, 3, temperature_c=30)).agent_mass_kg == pytest.approx(214.22, abs=0.01)


# --- end-to-end sizing --------------------------------------------------

def test_size_co2_end_to_end():
    # Room at 20 C, CO2 reference is 21 C: S = 0.56 * 293.15/294.15 = 0.5581,
    # mass = (240/0.5581) * (34/66) = 221.53 kg
    result = size_system(CO2, room_240())
    assert result.design_concentration_pct == 34.0
    assert result.agent_mass_kg == pytest.approx(221.53, abs=0.05)
    assert result.cylinder_kg == 45.0
    assert result.cylinders == 5  # ceil(220.78 / 45)
    assert result.discharge_time_s == 60
    assert result.hold_time_s is None  # no leakage area given


def test_size_fk_end_to_end():
    result = size_system(FK, room_240())
    assert result.agent_mass_kg == pytest.approx(198.02, abs=0.05)
    assert result.cylinders == math.ceil(198.02 / 50.0) == 4
    assert result.discharge_time_s == 10


def test_size_cylinder_rounding_and_custom_cylinder():
    result = size_system(CO2, room_240(), cylinder_kg=100)
    assert result.cylinders == 3  # ceil(220.78 / 100)
    small = size_system(FK, Room(2, 2, 2.5))  # 10 m3
    assert small.cylinders == 1


def test_size_rejects_concentration_outside_example_range():
    with pytest.raises(ValueError):
        size_system(CO2, room_240(), concentration_pct=20)  # below 34
    with pytest.raises(ValueError):
        size_system(FK, room_240(), concentration_pct=12)  # above 6.0


def test_size_uses_given_concentration():
    # At 20 C, S = 0.5581: (240/0.5581) * (40/60) = 286.69
    result = size_system(CO2, room_240(), concentration_pct=40)
    assert result.agent_mass_kg == pytest.approx(286.69, abs=0.01)


# --- hold time ----------------------------------------------------------

def test_hold_time_hand_computed():
    # FK, V=240, C=5.6 -> MEC 4.5, ELA=0.05: k=(0.05*0.25)/240,
    # t = -ln(4.5/5.6)/k = 4198.8 s
    room = Room(10, 8, 3, ela_m2=0.05)
    assert hold_time_s(room, 5.6, 4.5) == pytest.approx(4198.8, abs=1.0)


def test_hold_time_behaviour():
    big_leak = Room(10, 8, 3, ela_m2=0.5)
    small_leak = Room(10, 8, 3, ela_m2=0.05)
    assert hold_time_s(big_leak, 5.6, 4.5) == pytest.approx(419.9, abs=1.0)
    assert hold_time_s(small_leak, 5.6, 4.5) > hold_time_s(big_leak, 5.6, 4.5)
    assert hold_time_s(Room(10, 8, 3), 5.6, 4.5) is None
    assert hold_time_s(Room(10, 8, 3, ela_m2=0.05), 5.6, 5.6) == 0.0


# --- safety checks ------------------------------------------------------

def test_safety_occupied_co2_is_critical():
    result = size_system(CO2, Room(10, 8, 3, occupied=True))
    checks = run_safety_checks(result)
    assert any(c.level == "critical" and c.code == "co2_occupied"
               for c in checks)


def test_safety_unoccupied_co2_warns():
    result = size_system(CO2, room_240())
    checks = run_safety_checks(result)
    assert any(c.code == "co2_unoccupied" for c in checks)


def test_safety_clean_agent_occupied_no_co2_flag():
    result = size_system(FK, Room(10, 8, 3, occupied=True))
    codes = {c.code for c in run_safety_checks(result)}
    assert "co2_occupied" not in codes


def test_safety_openings_and_hold_time_flags():
    leaky = size_system(FK, Room(10, 8, 3, openings_m2=2.0, ela_m2=0.5))
    codes = {c.code for c in run_safety_checks(leaky)}
    assert "openings_too_large" in codes  # 2.0 m2 > 1% of 80 m2 floor
    assert "hold_time_short" in codes  # ~420 s < 600 s minimum


def test_safety_slow_discharge_flags():
    result = size_system(FK, room_240(), discharge_time_s=25)
    codes = {c.code for c in run_safety_checks(result)}
    assert "discharge_too_slow" in codes


def test_safety_clean_room_has_no_flags():
    # FK, tight room, no openings: only the "no_flags" ok entry
    result = size_system(FK, room_240())
    checks = run_safety_checks(result)
    assert checks == [c for c in checks if c.level == "ok"]
    assert checks[0].code == "no_flags"


# --- checklist ----------------------------------------------------------

def test_checklist_covers_suppression_and_detection():
    text = generate_checklist("Data Hall B")
    assert "Data Hall B" in text
    assert "CO2 safety" in text
    assert "Room integrity" in text
    assert "Template only" in text
    assert len(SECTIONS) == 6
    assert text.count("| [ ] |") == sum(len(items) for _, items in SECTIONS)


# --- CLI -----------------------------------------------------------------

def test_cli_size_json(tmp_path):
    out = tmp_path / "report.json"
    rc = main(["size", "--agent", "co2", "--length", "10", "--width", "8",
               "--height", "3", "--format", "json", "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text())
    assert payload["agent"] == "co2"
    assert payload["agent_mass_kg"] == pytest.approx(221.53, abs=0.05)
    assert payload["cylinders"] == 5
    assert any(c["code"] == "co2_unoccupied" for c in payload["safety_checks"])


def test_cli_size_occupied_co2_reports_critical(capsys):
    rc = main(["size", "--agent", "co2", "--length", "10", "--width", "8",
               "--height", "3", "--occupied"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "CRITICAL" in out
    assert "LETHAL" in out


def test_cli_audit_writes_checklist(tmp_path):
    out = tmp_path / "checklist.md"
    rc = main(["audit", "--site", "Data Hall B", "--output", str(out)])
    assert rc == 0
    assert "Data Hall B" in out.read_text()
    assert "Cylinder pressure" in out.read_text()


def test_cli_unknown_agent_fails():
    assert main(["size", "--agent", "argon", "--length", "10",
                 "--width", "8", "--height", "3"]) == 2


def test_cli_module_runs_as_script():
    proc = subprocess.run(
        [sys.executable, "-m", "suppression_planner", "size",
         "--agent", "fk-5-1-12", "--length", "10", "--width", "8",
         "--height", "3"],
        cwd=os.path.join(os.path.dirname(__file__), ".."),
        env={**os.environ, "PYTHONPATH": "src"},
        capture_output=True, text=True)
    assert proc.returncode == 0
    assert "198.02 kg" in proc.stdout
