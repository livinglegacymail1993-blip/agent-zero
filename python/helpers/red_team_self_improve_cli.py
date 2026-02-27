#!/usr/bin/env python3
"""
Red Team Self-Improve CLI

Run the simulation-safe multi-agent red-team lab directly from terminal.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


# Allow execution both as module and as script.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.red_team_self_improve import LabConfig, render_lab_report, run_red_team_self_improvement


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a simulation-safe, self-improving red-team multi-agent lab."
    )
    parser.add_argument(
        "--objective",
        default="Discover new adversary emulation approaches that improve defensive validation.",
        help="Primary objective for the red-team strategy lab.",
    )
    parser.add_argument(
        "--seed-approach",
        action="append",
        dest="seed_approaches",
        default=[],
        help=(
            "Seed approach to bootstrap idea generation. "
            "Pass multiple times for multiple seeds."
        ),
    )
    parser.add_argument(
        "--tactic-focus",
        action="append",
        default=[],
        help=(
            "Optional tactic focus (e.g., initial_access, privilege_escalation). "
            "Pass multiple times or comma-separate values."
        ),
    )
    parser.add_argument("--rounds", type=int, default=3, help="Number of learning rounds.")
    parser.add_argument("--agent-count", type=int, default=4, help="Number of cooperating agents.")
    parser.add_argument("--top-k", type=int, default=6, help="Number of final emergent approaches.")
    parser.add_argument(
        "--safety-mode",
        default="strict",
        choices=["strict", "permissive"],
        help="Safety mode. Strict blocks high-risk terms and reframes them.",
    )
    parser.add_argument("--seed", type=int, default=None, help="Optional explicit RNG seed.")
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Print full JSON report instead of human-readable summary.",
    )
    parser.add_argument(
        "--json-out",
        default="",
        help="Optional path to save full JSON report.",
    )
    return parser.parse_args()


def _normalize_focus(raw_focus: list[str]) -> list[str]:
    values: list[str] = []
    for item in raw_focus:
        parts = [part.strip() for part in item.split(",")]
        values.extend([part for part in parts if part])
    return values


def main() -> int:
    args = _parse_args()
    config = LabConfig(
        objective=args.objective,
        seed_approaches=args.seed_approaches,
        tactic_focus=_normalize_focus(args.tactic_focus),
        rounds=args.rounds,
        agent_count=args.agent_count,
        top_k=args.top_k,
        safety_mode=args.safety_mode,
        seed=args.seed,
    )
    report = run_red_team_self_improvement(config)
    report_data = report.to_dict()

    if args.json_output:
        print(json.dumps(report_data, indent=2))
    else:
        print(render_lab_report(report))

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")
        print(f"\nSaved JSON report to: {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
