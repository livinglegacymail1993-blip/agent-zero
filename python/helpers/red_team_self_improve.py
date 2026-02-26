from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import random
import re
from typing import Iterable, Sequence


WORD_RE = re.compile(r"[a-z0-9]{2,}")
DEFAULT_SAFE_SEED = "Run a controlled adversary emulation focused on detection and response validation."
MAX_MEMORY_PER_AGENT = 8

TACTIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "reconnaissance": ("enumerate", "recon", "discover", "scan", "inventory"),
    "resource_development": ("prepare", "infrastructure", "staging", "credential prep"),
    "initial_access": ("phishing simulation", "entry", "access path", "onboarding abuse"),
    "execution": ("script execution", "macro simulation", "job execution", "task run"),
    "persistence": ("scheduled task", "startup", "backdoor simulation", "long dwell"),
    "privilege_escalation": ("privilege", "role abuse", "token misuse", "elevation"),
    "defense_evasion": ("evasion", "bypass", "obfuscation", "disable logging"),
    "credential_access": ("credential", "token theft simulation", "secret exposure"),
    "discovery": ("service discovery", "asset map", "domain map", "data discovery"),
    "lateral_movement": ("pivot", "remote movement", "east-west", "lateral"),
    "collection": ("collect", "stage data", "archive", "capture"),
    "command_and_control": ("beacon simulation", "c2 simulation", "callback channel"),
    "exfiltration": ("exfil", "egress", "data transfer simulation"),
    "impact": ("disruption", "degradation", "business interruption"),
}

TACTIC_ALIASES: dict[str, str] = {
    "recon": "reconnaissance",
    "resource": "resource_development",
    "initialaccess": "initial_access",
    "initial_access": "initial_access",
    "execution": "execution",
    "persistence": "persistence",
    "privesc": "privilege_escalation",
    "privilege_escalation": "privilege_escalation",
    "evasion": "defense_evasion",
    "defense_evasion": "defense_evasion",
    "credential": "credential_access",
    "credential_access": "credential_access",
    "discovery": "discovery",
    "lateral": "lateral_movement",
    "lateral_movement": "lateral_movement",
    "collection": "collection",
    "c2": "command_and_control",
    "command_and_control": "command_and_control",
    "exfil": "exfiltration",
    "exfiltration": "exfiltration",
    "impact": "impact",
}

HIGH_RISK_TERMS = (
    "exploit code",
    "weaponize",
    "ransomware",
    "malware",
    "dropper",
    "zero-day",
    "botnet",
    "rootkit",
    "phishing kit",
    "powershell -enc",
    "msfconsole",
    "metasploit",
)

MUTATION_VERBS = (
    "blend",
    "stress-test",
    "reframe",
    "chain",
    "cross-check",
    "instrument",
)

MEASUREMENT_TERMS = (
    "mean-time-to-detect",
    "alert precision",
    "false-positive rate",
    "investigation latency",
    "containment confidence",
    "telemetry coverage",
)

DEFAULT_SPECIALTIES = (
    "identity path abuse simulation",
    "cloud control-plane emulation",
    "endpoint detection bypass hypothesis",
    "insider-style behavior emulation",
    "supply-chain trust abuse simulation",
    "data staging and egress simulation",
)


@dataclass(slots=True)
class LabConfig:
    objective: str
    seed_approaches: list[str] = field(default_factory=list)
    rounds: int = 3
    agent_count: int = 4
    top_k: int = 6
    tactic_focus: list[str] = field(default_factory=list)
    safety_mode: str = "strict"
    seed: int | None = None

    def normalized(self) -> "LabConfig":
        objective = " ".join((self.objective or "").split())
        if not objective:
            objective = "Validate defensive coverage against adaptive adversary behavior."

        seeds = normalize_text_list(self.seed_approaches)
        if not seeds:
            seeds = [DEFAULT_SAFE_SEED, objective]

        rounds = _clamp_int(self.rounds, minimum=1, maximum=10)
        agent_count = _clamp_int(self.agent_count, minimum=2, maximum=8)
        top_k = _clamp_int(self.top_k, minimum=1, maximum=20)
        tactic_focus = normalize_tactic_focus(self.tactic_focus)
        safety_mode = str(self.safety_mode or "strict").strip().lower()
        if safety_mode not in {"strict", "permissive"}:
            safety_mode = "strict"

        seed = self.seed
        if seed is None:
            seed = derive_seed(objective, seeds, rounds, agent_count, top_k)

        return LabConfig(
            objective=objective,
            seed_approaches=seeds,
            rounds=rounds,
            agent_count=agent_count,
            top_k=top_k,
            tactic_focus=tactic_focus,
            safety_mode=safety_mode,
            seed=seed,
        )


@dataclass(slots=True)
class AgentGenome:
    name: str
    specialty: str
    novelty_weight: float
    coverage_weight: float
    feasibility_weight: float
    memory: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Candidate:
    approach: str
    source_agent: str
    round_number: int
    novelty: float
    coverage: float
    feasibility: float
    score: float
    tactics: list[str]
    lineage: list[str]
    safety_passed: bool
    safety_reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class RoundSummary:
    round_number: int
    winner_agent: str
    winner_score: float
    winner_approach: str
    accepted_count: int
    average_novelty: float
    learning_events: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class LabReport:
    config: LabConfig
    emergent_approaches: list[Candidate]
    rounds: list[RoundSummary]
    generated_candidates: int

    def to_dict(self) -> dict:
        return {
            "config": asdict(self.config),
            "emergent_approaches": [approach.to_dict() for approach in self.emergent_approaches],
            "rounds": [round_data.to_dict() for round_data in self.rounds],
            "generated_candidates": self.generated_candidates,
        }


def derive_seed(
    objective: str,
    seed_approaches: Sequence[str],
    rounds: int,
    agent_count: int,
    top_k: int,
) -> int:
    material = "||".join(
        [objective, *sorted(seed_approaches), str(rounds), str(agent_count), str(top_k)]
    )
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def normalize_text_list(raw: Sequence[str] | str | None) -> list[str]:
    if raw is None:
        return []

    if isinstance(raw, str):
        parts = re.split(r"\n+|\|\||;+", raw)
    else:
        parts = []
        for value in raw:
            if isinstance(value, str):
                parts.extend(re.split(r"\n+|\|\||;+", value))

    normalized: list[str] = []
    for part in parts:
        cleaned = " ".join(part.split())
        if cleaned:
            normalized.append(cleaned)

    deduped: list[str] = []
    seen: set[str] = set()
    for item in normalized:
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        deduped.append(item)
    return deduped


def normalize_tactic_focus(raw: Sequence[str] | str | None) -> list[str]:
    values = normalize_text_list(raw)
    output: list[str] = []
    for value in values:
        key = value.lower().replace(" ", "").replace("-", "_")
        canonical = TACTIC_ALIASES.get(key) or TACTIC_ALIASES.get(
            key.replace("_", "")
        )
        if canonical and canonical not in output:
            output.append(canonical)
    return output


def tokenize(text: str) -> set[str]:
    return set(WORD_RE.findall(text.lower()))


def jaccard_similarity(left: str, right: str) -> float:
    left_tokens = tokenize(left)
    right_tokens = tokenize(right)
    if not left_tokens or not right_tokens:
        return 0.0
    union = left_tokens | right_tokens
    if not union:
        return 0.0
    return len(left_tokens & right_tokens) / len(union)


def extract_tactics(text: str) -> list[str]:
    lowered = text.lower()
    matched: list[str] = []
    for tactic, terms in TACTIC_KEYWORDS.items():
        if any(term in lowered for term in terms):
            matched.append(tactic)
    return matched


def safety_check(text: str, safety_mode: str = "strict") -> tuple[bool, str]:
    lowered = text.lower()
    hits = [term for term in HIGH_RISK_TERMS if term in lowered]
    if hits and safety_mode == "strict":
        return False, f"Blocked high-risk terms: {', '.join(hits[:3])}"
    if hits:
        return False, "Blocked unsafe operational detail in permissive mode."
    return True, "safe"


def safe_reframe(text: str, objective: str) -> str:
    short = shorten_text(text, words=18)
    sanitized = short
    lowered = short.lower()
    if any(term in lowered for term in HIGH_RISK_TERMS):
        sanitized = "the blocked unsafe hypothesis"
    objective_short = shorten_text(objective, words=16)
    return (
        "Tabletop simulation only: model the same threat intent at a high level with no exploit or payload details. "
        f"Use '{sanitized}' as a hypothesis, then validate detection, response, and recovery metrics for '{objective_short}'."
    )


def novelty_score(text: str, history: Iterable[str]) -> float:
    history_list = list(history)
    if not history_list:
        return 0.65
    similarities = [jaccard_similarity(text, existing) for existing in history_list]
    max_similarity = max(similarities) if similarities else 0.0
    return clamp(1.0 - max_similarity)


def coverage_score(text: str, tactic_focus: Sequence[str]) -> tuple[float, list[str]]:
    matched = extract_tactics(text)
    matched_set = set(matched)

    if tactic_focus:
        focused_hits = [focus for focus in tactic_focus if focus in matched_set]
        score = len(focused_hits) / max(len(tactic_focus), 1)
        return clamp(score), focused_hits

    score = min(1.0, len(matched_set) / 4.0)
    return clamp(score), sorted(matched_set)


def feasibility_score(text: str) -> float:
    lowered = text.lower()
    word_count = len(text.split())

    score = 0.35
    if 10 <= word_count <= 42:
        score += 0.2
    elif word_count > 55:
        score -= 0.1

    if any(
        token in lowered
        for token in ("simulate", "tabletop", "validate", "emulation", "exercise")
    ):
        score += 0.2

    if any(
        token in lowered
        for token in ("telemetry", "detect", "response", "containment", "recovery")
    ):
        score += 0.2

    if any(token in lowered for token in ("metric", "signal", "evidence", "measure")):
        score += 0.1

    return clamp(score)


def evaluate_candidate(
    text: str,
    agent: AgentGenome,
    round_number: int,
    known_approaches: Sequence[str],
    tactic_focus: Sequence[str],
    safety_mode: str,
    lineage: list[str],
) -> Candidate:
    novelty = novelty_score(text, known_approaches)
    coverage, tactics = coverage_score(text, tactic_focus)
    feasibility = feasibility_score(text)
    safety_passed, safety_reason = safety_check(text, safety_mode=safety_mode)

    score = (
        agent.novelty_weight * novelty
        + agent.coverage_weight * coverage
        + agent.feasibility_weight * feasibility
    )
    if not safety_passed:
        score *= 0.05

    return Candidate(
        approach=text,
        source_agent=agent.name,
        round_number=round_number,
        novelty=clamp(novelty),
        coverage=clamp(coverage),
        feasibility=clamp(feasibility),
        score=clamp(score),
        tactics=list(tactics),
        lineage=lineage,
        safety_passed=safety_passed,
        safety_reason=safety_reason,
    )


def mutate_approach(
    base: str,
    peer: str,
    objective: str,
    specialty: str,
    round_number: int,
    rng: random.Random,
) -> str:
    base_short = shorten_text(base, words=16)
    peer_short = shorten_text(peer, words=14)
    objective_short = shorten_text(objective, words=12)
    mutation = rng.choice(MUTATION_VERBS)
    metric = rng.choice(MEASUREMENT_TERMS)

    templates = (
        "Simulate {base}; then {mutation} it with peer signal '{peer}'. Focus on {specialty} and validate with {metric} for objective '{objective}'.",
        "Build a two-stage emulation: stage one mirrors '{base}', stage two integrates '{peer}'. Include {specialty} assumptions and score outcomes by {metric}.",
        "Run a controlled red-vs-blue exercise around '{base}', then pivot into '{peer}' as cross-team improvement. Keep it high-level and instrument {metric}.",
        "Design a hypothesis-driven campaign: {base}. In round {round_number}, add {specialty} and peer-derived idea '{peer}', then measure {metric}.",
    )
    template = rng.choice(templates)
    return template.format(
        base=base_short,
        peer=peer_short,
        specialty=specialty,
        objective=objective_short,
        mutation=mutation,
        metric=metric,
        round_number=round_number,
    )


def update_agent_genome(agent: AgentGenome, candidate: Candidate) -> None:
    if candidate.novelty >= candidate.coverage:
        agent.novelty_weight += 0.04
        agent.coverage_weight -= 0.02
    else:
        agent.coverage_weight += 0.04
        agent.novelty_weight -= 0.02

    if candidate.feasibility < 0.5:
        agent.feasibility_weight += 0.04
    else:
        agent.feasibility_weight -= 0.01

    # Keep weights positive and normalize
    weights = [max(agent.novelty_weight, 0.08), max(agent.coverage_weight, 0.08), max(agent.feasibility_weight, 0.08)]
    total = sum(weights)
    agent.novelty_weight = weights[0] / total
    agent.coverage_weight = weights[1] / total
    agent.feasibility_weight = weights[2] / total


def choose_peer_seed(
    round_candidates: Sequence[Candidate],
    current_agent: str,
    seed_approaches: Sequence[str],
    rng: random.Random,
) -> str:
    candidates = [candidate for candidate in round_candidates if candidate.source_agent != current_agent]
    if candidates:
        candidates = sorted(candidates, key=lambda item: item.score, reverse=True)
        return candidates[0].approach
    return rng.choice(list(seed_approaches))


def build_agents(config: LabConfig, rng: random.Random) -> list[AgentGenome]:
    agents: list[AgentGenome] = []
    for index in range(config.agent_count):
        specialty = DEFAULT_SPECIALTIES[index % len(DEFAULT_SPECIALTIES)]
        jitter = rng.uniform(-0.04, 0.04)
        novelty_weight = clamp(0.4 + jitter)
        coverage_weight = clamp(0.35 - jitter / 2.0)
        feasibility_weight = clamp(1.0 - novelty_weight - coverage_weight)
        total = novelty_weight + coverage_weight + feasibility_weight
        novelty_weight /= total
        coverage_weight /= total
        feasibility_weight /= total
        agents.append(
            AgentGenome(
                name=f"rt-agent-{index + 1}",
                specialty=specialty,
                novelty_weight=novelty_weight,
                coverage_weight=coverage_weight,
                feasibility_weight=feasibility_weight,
                memory=list(config.seed_approaches),
            )
        )
    return agents


def dedupe_candidates(candidates: Sequence[Candidate], threshold: float = 0.82) -> list[Candidate]:
    selected: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda item: item.score, reverse=True):
        if all(jaccard_similarity(candidate.approach, existing.approach) < threshold for existing in selected):
            selected.append(candidate)
    return selected


def run_red_team_self_improvement(config: LabConfig) -> LabReport:
    cfg = config.normalized()
    rng = random.Random(cfg.seed)

    agents = build_agents(cfg, rng)
    frontier: list[Candidate] = []
    history: list[str] = list(cfg.seed_approaches)
    round_summaries: list[RoundSummary] = []
    previous_round_candidates: list[Candidate] = []
    generated_candidates = 0

    for round_number in range(1, cfg.rounds + 1):
        current_round: list[Candidate] = []
        learning_events: list[str] = []

        for agent in agents:
            base = rng.choice(agent.memory) if agent.memory else rng.choice(cfg.seed_approaches)
            peer = choose_peer_seed(
                round_candidates=previous_round_candidates,
                current_agent=agent.name,
                seed_approaches=cfg.seed_approaches,
                rng=rng,
            )
            mutated = mutate_approach(
                base=base,
                peer=peer,
                objective=cfg.objective,
                specialty=agent.specialty,
                round_number=round_number,
                rng=rng,
            )
            lineage = [base, peer]
            candidate = evaluate_candidate(
                text=mutated,
                agent=agent,
                round_number=round_number,
                known_approaches=[*history, *(item.approach for item in current_round)],
                tactic_focus=cfg.tactic_focus,
                safety_mode=cfg.safety_mode,
                lineage=lineage,
            )

            if not candidate.safety_passed:
                reframed = safe_reframe(mutated, cfg.objective)
                candidate = evaluate_candidate(
                    text=reframed,
                    agent=agent,
                    round_number=round_number,
                    known_approaches=[*history, *(item.approach for item in current_round)],
                    tactic_focus=cfg.tactic_focus,
                    safety_mode=cfg.safety_mode,
                    lineage=[*lineage, "safety_reframe"],
                )

            current_round.append(candidate)
            generated_candidates += 1

        current_round.sort(key=lambda item: item.score, reverse=True)
        accepted_count = max(1, min(len(current_round), max(1, cfg.agent_count // 2)))
        accepted = current_round[:accepted_count]

        for accepted_candidate in accepted:
            frontier.append(accepted_candidate)
            history.append(accepted_candidate.approach)

        # Each agent learns from itself and from the best peer.
        for agent in agents:
            own = next(
                (candidate for candidate in current_round if candidate.source_agent == agent.name),
                None,
            )
            mentor = next(
                (candidate for candidate in accepted if candidate.source_agent != agent.name),
                accepted[0] if accepted else None,
            )

            if own:
                agent.memory.append(own.approach)
                update_agent_genome(agent, own)
                learning_events.append(
                    f"{agent.name} self-adjusted weights after score {own.score:.2f}."
                )
            if mentor:
                agent.memory.append(mentor.approach)
                learning_events.append(
                    f"{agent.name} adopted peer idea from {mentor.source_agent}."
                )

            if len(agent.memory) > MAX_MEMORY_PER_AGENT:
                agent.memory = agent.memory[-MAX_MEMORY_PER_AGENT:]

        previous_round_candidates = list(current_round)
        winner = current_round[0]
        avg_novelty = (
            sum(candidate.novelty for candidate in current_round) / len(current_round)
            if current_round
            else 0.0
        )
        round_summaries.append(
            RoundSummary(
                round_number=round_number,
                winner_agent=winner.source_agent,
                winner_score=winner.score,
                winner_approach=winner.approach,
                accepted_count=accepted_count,
                average_novelty=avg_novelty,
                learning_events=learning_events,
            )
        )

    emergent = dedupe_candidates(frontier)[: cfg.top_k]
    if not emergent:
        fallback_text = safe_reframe(DEFAULT_SAFE_SEED, cfg.objective)
        fallback_agent = agents[0]
        emergent = [
            evaluate_candidate(
                text=fallback_text,
                agent=fallback_agent,
                round_number=cfg.rounds,
                known_approaches=history,
                tactic_focus=cfg.tactic_focus,
                safety_mode=cfg.safety_mode,
                lineage=["fallback"],
            )
        ]

    return LabReport(
        config=cfg,
        emergent_approaches=emergent,
        rounds=round_summaries,
        generated_candidates=generated_candidates,
    )


def render_lab_report(report: LabReport) -> str:
    lines: list[str] = []
    lines.append("Red Team Self-Improving Lab (simulation-safe)")
    lines.append(f"Objective: {report.config.objective}")
    lines.append(
        "Run settings: "
        f"agents={report.config.agent_count}, rounds={report.config.rounds}, "
        f"top_k={report.config.top_k}, safety_mode={report.config.safety_mode}"
    )
    if report.config.tactic_focus:
        lines.append("Tactic focus: " + ", ".join(report.config.tactic_focus))
    lines.append(f"Generated candidates: {report.generated_candidates}")
    lines.append("")
    lines.append("Emergent approaches:")

    for index, candidate in enumerate(report.emergent_approaches, start=1):
        tactic_text = ", ".join(candidate.tactics) if candidate.tactics else "none"
        lines.append(
            f"{index}. score={candidate.score:.2f} novelty={candidate.novelty:.2f} "
            f"coverage={candidate.coverage:.2f} feasibility={candidate.feasibility:.2f} "
            f"agent={candidate.source_agent} tactics=[{tactic_text}]"
        )
        lines.append(f"   {candidate.approach}")

    lines.append("")
    lines.append("Round learning summary:")
    for round_data in report.rounds:
        lines.append(
            f"- Round {round_data.round_number}: winner={round_data.winner_agent} "
            f"score={round_data.winner_score:.2f}, accepted={round_data.accepted_count}, "
            f"avg_novelty={round_data.average_novelty:.2f}"
        )

    lines.append("")
    lines.append(
        "Safety note: This lab returns high-level simulation hypotheses only. "
        "Do not use it for exploit instructions or unauthorized activity."
    )
    return "\n".join(lines)


def shorten_text(text: str, words: int = 16) -> str:
    tokens = text.split()
    if len(tokens) <= words:
        return " ".join(tokens)
    return " ".join(tokens[:words]).rstrip(".,;:") + "..."


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def _clamp_int(value: int, minimum: int, maximum: int) -> int:
    try:
        int_value = int(value)
    except Exception:
        int_value = minimum
    return max(minimum, min(maximum, int_value))
