from __future__ import annotations

import json

from python.helpers.red_team_self_improve import (
    LabConfig,
    normalize_tactic_focus,
    normalize_text_list,
    render_lab_report,
    run_red_team_self_improvement,
)
from python.helpers.tool import Response, Tool


DATA_NAME_LAST_REPORT = "_red_team_self_improve_last_report"


class RedTeamSelfImprove(Tool):
    async def execute(self, **kwargs) -> Response:
        method = (
            str(kwargs.get("method") or self.args.get("method") or self.method or "run")
            .strip()
            .lower()
        )

        if method == "run":
            return self._run(kwargs)
        if method == "last":
            return self._last_report()

        return Response(
            message="Error: invalid method. Supported methods are 'run' and 'last'.",
            break_loop=False,
        )

    def _run(self, kwargs: dict) -> Response:
        config = self._build_config(kwargs)
        report = run_red_team_self_improvement(config)
        report_data = report.to_dict()
        self.agent.set_data(DATA_NAME_LAST_REPORT, report_data)

        message = render_lab_report(report)
        return Response(
            message=message,
            break_loop=False,
            additional={"red_team_self_improve": report_data},
        )

    def _last_report(self) -> Response:
        last_report = self.agent.get_data(DATA_NAME_LAST_REPORT)
        if not last_report:
            return Response(
                message=(
                    "No saved report found. Run red_team_self_improve first with method='run'."
                ),
                break_loop=False,
            )

        summary = self._summarize_saved_report(last_report)
        return Response(
            message=summary,
            break_loop=False,
            additional={"red_team_self_improve": last_report},
        )

    def _build_config(self, kwargs: dict) -> LabConfig:
        objective = str(kwargs.get("objective") or kwargs.get("goal") or "").strip()
        if not objective:
            objective = (
                "Discover new adversary emulation approaches that improve defensive validation."
            )

        seeds_raw = kwargs.get(
            "seed_approaches",
            kwargs.get("approaches", kwargs.get("seeds", "")),
        )
        tactics_raw = kwargs.get("tactic_focus", kwargs.get("focus", ""))

        rounds = self._safe_int(kwargs.get("rounds", 3), 3)
        agent_count = self._safe_int(kwargs.get("agent_count", kwargs.get("agents", 4)), 4)
        top_k = self._safe_int(kwargs.get("top_k", 6), 6)
        safety_mode = str(kwargs.get("safety_mode", "strict")).strip().lower()
        explicit_seed = kwargs.get("seed")

        try:
            seed = int(explicit_seed) if explicit_seed is not None else None
        except Exception:
            seed = None

        return LabConfig(
            objective=objective,
            seed_approaches=normalize_text_list(seeds_raw),
            rounds=rounds,
            agent_count=agent_count,
            top_k=top_k,
            tactic_focus=normalize_tactic_focus(tactics_raw),
            safety_mode=safety_mode,
            seed=seed,
        )

    def _summarize_saved_report(self, report: dict) -> str:
        config = report.get("config", {})
        approaches = report.get("emergent_approaches", [])
        rounds = report.get("rounds", [])

        lines = []
        lines.append("Last red_team_self_improve report:")
        lines.append(
            f"Objective: {config.get('objective', 'n/a')}"
        )
        lines.append(
            "Run settings: "
            f"agents={config.get('agent_count', 'n/a')}, "
            f"rounds={config.get('rounds', 'n/a')}, "
            f"top_k={config.get('top_k', 'n/a')}, "
            f"safety_mode={config.get('safety_mode', 'n/a')}"
        )
        lines.append(f"Rounds captured: {len(rounds)}")
        lines.append("")
        lines.append("Top approaches:")

        for index, item in enumerate(approaches[:5], start=1):
            try:
                score = float(item.get("score", 0.0))
            except Exception:
                score = 0.0
            lines.append(
                f"{index}. score={score:.2f} agent={item.get('source_agent', 'n/a')}"
            )
            lines.append(f"   {item.get('approach', '')}")

        lines.append("")
        lines.append("JSON preview:")
        lines.append(json.dumps(report, indent=2)[:2000])
        return "\n".join(lines)

    def _safe_int(self, value: object, default: int) -> int:
        try:
            return int(value)
        except Exception:
            return default
