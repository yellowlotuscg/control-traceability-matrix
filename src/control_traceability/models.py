from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class EvidenceResult(StrEnum):
    PASS = "pass"
    EXCEPTION = "exception"
    NOT_TESTED = "not_tested"


class FindingStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


class Treatment(StrEnum):
    MITIGATE = "mitigate"
    ACCEPT = "accept"


class MilestoneStatus(StrEnum):
    OPEN = "open"
    COMPLETE = "complete"


class Level(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class Coverage(StrEnum):
    OUT_OF_SCOPE = "out_of_scope"
    TESTED = "tested"
    NOT_TESTED = "not_tested"
    RECORDED_GAP = "recorded_gap"
    MISSING = "missing"


# Multiplying the ranks would treat moderate x moderate as worse than high x low.
# This is the scale the report uses. It is not NIST SP 800-30.
_RATING: dict[tuple[Level, Level], Level] = {
    (Level.LOW, Level.LOW): Level.LOW,
    (Level.LOW, Level.MODERATE): Level.LOW,
    (Level.LOW, Level.HIGH): Level.MODERATE,
    (Level.MODERATE, Level.LOW): Level.LOW,
    (Level.MODERATE, Level.MODERATE): Level.MODERATE,
    (Level.MODERATE, Level.HIGH): Level.HIGH,
    (Level.HIGH, Level.LOW): Level.MODERATE,
    (Level.HIGH, Level.MODERATE): Level.HIGH,
    (Level.HIGH, Level.HIGH): Level.HIGH,
}


def residual_rating(likelihood: Level, impact: Level) -> Level:
    try:
        return _RATING[(likelihood, impact)]
    except KeyError:
        raise AssertionError(f"no rating for {likelihood.value} x {impact.value}") from None


@dataclass(frozen=True, slots=True)
class Control:
    id: str
    family: str
    title: str
    statement: str
    in_scope: bool


@dataclass(frozen=True, slots=True)
class Evidence:
    id: str
    control_id: str
    title: str
    owner: str
    tested_by: str
    date: date
    result: EvidenceResult
    notes: str


@dataclass(frozen=True, slots=True)
class Finding:
    id: str
    control_id: str
    title: str
    status: FindingStatus
    severity: Level
    description: str
    identified_on: date
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Milestone:
    id: str
    action: str
    owner: str
    due: date
    status: MilestoneStatus


@dataclass(frozen=True, slots=True)
class RiskAcceptance:
    owner: str
    expires_on: date
    rationale: str


@dataclass(frozen=True, slots=True)
class Risk:
    id: str
    control_id: str
    title: str
    statement: str
    likelihood: Level
    impact: Level
    treatment: Treatment
    finding_id: str | None = None
    acceptance: RiskAcceptance | None = None
    milestones: tuple[Milestone, ...] = ()


@dataclass(frozen=True, slots=True)
class Assessment:
    system: str
    system_id: str
    organization: str
    baseline: str
    assessment_id: str
    as_of: date
    period_start: date
    period_end: date
    summary: str
    controls: tuple[Control, ...]
    evidence: tuple[Evidence, ...]
    findings: tuple[Finding, ...]
    risks: tuple[Risk, ...]
