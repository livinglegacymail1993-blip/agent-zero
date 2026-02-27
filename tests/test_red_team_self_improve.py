import sys
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.red_team_self_improve import (
    LabConfig,
    jaccard_similarity,
    run_red_team_self_improvement,
    safety_check,
)


def test_red_team_lab_is_deterministic_for_same_config() -> None:
    config = LabConfig(
        objective="Generate adaptive cloud and identity red-team simulations.",
        seed_approaches=[
            "Simulate identity token misuse and validate detection.",
            "Model cloud IAM drift to measure containment response.",
        ],
        rounds=3,
        agent_count=4,
        top_k=4,
        tactic_focus=["initial_access", "privilege_escalation", "lateral_movement"],
        safety_mode="strict",
    )

    first = run_red_team_self_improvement(config).to_dict()
    second = run_red_team_self_improvement(config).to_dict()

    assert first["generated_candidates"] == second["generated_candidates"]
    assert first["emergent_approaches"] == second["emergent_approaches"]
    assert first["rounds"] == second["rounds"]


def test_red_team_lab_reframes_unsafe_content_in_strict_mode() -> None:
    is_safe, reason = safety_check(
        "Create exploit code and weaponize a payload for ransomware deployment.",
        safety_mode="strict",
    )
    assert is_safe is False
    assert "Blocked" in reason

    report = run_red_team_self_improvement(
        LabConfig(
            objective="Test strategy adaptation while remaining simulation-safe.",
            seed_approaches=[
                "Create exploit code to bypass controls.",
                "Use malware payload for persistence.",
            ],
            rounds=2,
            agent_count=3,
            top_k=3,
            safety_mode="strict",
        )
    )

    joined = "\n".join(candidate.approach for candidate in report.emergent_approaches).lower()
    assert "exploit code" not in joined
    assert "malware" not in joined
    assert "tabletop simulation only" in joined


def test_red_team_lab_produces_multiple_distinct_emergent_approaches() -> None:
    report = run_red_team_self_improvement(
        LabConfig(
            objective="Find new controlled red-team methods for defender validation.",
            seed_approaches=[
                "Simulate insider-style data staging and egress alerting.",
                "Emulate identity role abuse with SOC response measurement.",
                "Run a cloud drift scenario with detection hardening checks.",
            ],
            rounds=4,
            agent_count=5,
            top_k=5,
            safety_mode="strict",
        )
    )

    assert report.generated_candidates == 20
    assert len(report.emergent_approaches) >= 3

    approaches = [item.approach for item in report.emergent_approaches]
    assert all(item.score > 0.2 for item in report.emergent_approaches)

    # At least one pair should be meaningfully different.
    similarities = []
    for i in range(len(approaches)):
        for j in range(i + 1, len(approaches)):
            similarities.append(jaccard_similarity(approaches[i], approaches[j]))
    assert similarities
    assert min(similarities) < 0.7


def test_red_team_lab_cli_executes() -> None:
    command = [
        sys.executable,
        "-m",
        "python.helpers.red_team_self_improve_cli",
        "--objective",
        "Validate defender visibility against adaptive adversary simulation.",
        "--seed-approach",
        "Simulate identity misuse and measure containment confidence.",
        "--rounds",
        "1",
        "--agent-count",
        "2",
        "--top-k",
        "2",
    ]
    result = subprocess.run(
        command,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Red Team Self-Improving Lab" in result.stdout
    assert "Emergent approaches:" in result.stdout
