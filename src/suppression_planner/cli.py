"""Command-line interface: `size` and `audit` subcommands."""

from __future__ import annotations

import argparse
import json
import sys

from .agents import load_agents
from .checklist import generate_checklist
from .room import Room
from .safety import run_safety_checks
from .sizing import size_system


def _format_size(result, checks) -> str:
    r = result
    lines = [
        "# Fire Suppression Sizing",
        "",
        f"Agent: {r.agent.display_name} ({r.agent.key})",
        f"Room: {r.room.length_m} x {r.room.width_m} x {r.room.height_m} m",
        f"Volume: {r.room.volume_m3:.2f} m3   Floor: {r.room.floor_area_m2:.2f} m2",
        f"Temperature: {r.room.temperature_c:.1f} C   Pressure: {r.room.pressure_kpa:.1f} kPa",
        f"Design concentration: {r.design_concentration_pct:.1f}%",
        f"Specific volume: {r.specific_volume_m3_per_kg:.4f} m3/kg",
        f"Agent required: {r.agent_mass_kg:.2f} kg",
        f"Cylinders: {r.cylinders} x {r.cylinder_kg:.0f} kg",
        f"Discharge time: {r.discharge_time_s:.0f} s (limit {r.agent.discharge_time_limit_s:.0f} s)",
    ]
    if r.hold_time_s is None:
        lines.append("Hold time: not estimated (no leakage area given)")
    else:
        lines.append(f"Hold time (approx.): {r.hold_time_s:.0f} s")
    lines.append("")
    lines.append("## Safety checks")
    for c in checks:
        lines.append(f"- [{c.level.upper()}] {c.code}: {c.message}")
    lines.append("")
    lines.append("Design aid only — final design by a licensed "
                 "fire-protection engineer (see README).")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="suppression-planner",
        description="Fire suppression sizing + audit aid for data centres "
                    "(design aid only — not certified engineering).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_size = sub.add_parser("size", help="size a total-flooding system")
    p_size.add_argument("--agent", required=True,
                        help="agent key from data/agents.yaml (co2, fk-5-1-12, hfc-227ea)")
    p_size.add_argument("--length", type=float, required=True)
    p_size.add_argument("--width", type=float, required=True)
    p_size.add_argument("--height", type=float, required=True)
    p_size.add_argument("--concentration", type=float, default=None,
                        help="design concentration % (default: agent default)")
    p_size.add_argument("--temperature", type=float, default=20.0)
    p_size.add_argument("--pressure-kpa", type=float, default=101.325)
    p_size.add_argument("--cylinder-kg", type=float, default=None)
    p_size.add_argument("--discharge-time", type=float, default=None)
    p_size.add_argument("--openings-m2", type=float, default=0.0)
    p_size.add_argument("--ela-m2", type=float, default=None)
    p_size.add_argument("--occupied", action="store_true")
    p_size.add_argument("--output", default=None,
                        help="write report to this file (.md or .json)")
    p_size.add_argument("--format", choices=["md", "json"], default="md")

    p_audit = sub.add_parser("audit", help="print the audit checklist")
    p_audit.add_argument("--site", required=True)
    p_audit.add_argument("--output", default=None,
                         help="write checklist to this file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "audit":
            text = generate_checklist(args.site)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as fh:
                    fh.write(text)
                print(f"Wrote {args.output}")
            else:
                print(text)
            return 0

        agents = load_agents()
        if args.agent not in agents:
            print(f"error: unknown agent '{args.agent}' "
                  f"(available: {', '.join(sorted(agents))})", file=sys.stderr)
            return 2
        room = Room(length_m=args.length, width_m=args.width,
                    height_m=args.height, openings_m2=args.openings_m2,
                    ela_m2=args.ela_m2, occupied=args.occupied,
                    temperature_c=args.temperature,
                    pressure_kpa=args.pressure_kpa)
        result = size_system(agents[args.agent], room,
                             concentration_pct=args.concentration,
                             cylinder_kg=args.cylinder_kg,
                             discharge_time_s=args.discharge_time)
        checks = run_safety_checks(result)
        if args.format == "json":
            payload = result.as_dict()
            payload["safety_checks"] = [
                {"level": c.level, "code": c.code, "message": c.message}
                for c in checks]
            text = json.dumps(payload, indent=2)
        else:
            text = _format_size(result, checks)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            print(f"Wrote {args.output}")
        else:
            print(text)
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
