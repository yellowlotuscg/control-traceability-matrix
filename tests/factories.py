from __future__ import annotations

from datetime import date
from pathlib import Path

from control_traceability.models import (
    Assessment,
    Control,
    Evidence,
    EvidenceResult,
    Finding,
    FindingStatus,
    Level,
    Milestone,
    MilestoneStatus,
    Risk,
    RiskAcceptance,
    Treatment,
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
AS_OF = date(2026, 6, 1)


def control(
    control_id: str = "AC-2",
    *,
    in_scope: bool = True,
    title: str = "Account lifecycle",
) -> Control:
    return Control(
        id=control_id,
        family="Access Control",
        title=title,
        statement="Create, review, and remove accounts.",
        in_scope=in_scope,
    )


def workpaper(
    evidence_id: str = "WP-AC-2-01",
    control_id: str = "AC-2",
    result: EvidenceResult = EvidenceResult.PASS,
    *,
    on: date | None = None,
) -> Evidence:
    return Evidence(
        id=evidence_id,
        control_id=control_id,
        title="Sample",
        owner="Priya Raman",
        tested_by="Owen Blake",
        date=on or date(2026, 3, 11),
        result=result,
        notes="Fixture workpaper.",
    )


def finding(
    finding_id: str = "F-AC2",
    control_id: str = "AC-2",
    status: FindingStatus = FindingStatus.OPEN,
    evidence_ids: tuple[str, ...] = (),
) -> Finding:
    return Finding(
        id=finding_id,
        control_id=control_id,
        title="Fixture finding",
        status=status,
        severity=Level.MODERATE,
        description="Fixture.",
        identified_on=date(2026, 3, 12),
        evidence_ids=evidence_ids,
    )


def milestone(
    milestone_id: str = "M-1",
    *,
    due: date | None = None,
    status: MilestoneStatus = MilestoneStatus.OPEN,
) -> Milestone:
    return Milestone(
        id=milestone_id,
        action="Do the thing.",
        owner="Priya Raman",
        due=due or date(2026, 4, 30),
        status=status,
    )


def acceptance(
    owner: str = "Dana Cho",
    expires_on: date | None = None,
) -> RiskAcceptance:
    return RiskAcceptance(
        owner=owner,
        expires_on=expires_on or date(2026, 12, 31),
        rationale="Fixture acceptance.",
    )


def risk(
    risk_id: str = "R-AC2",
    control_id: str = "AC-2",
    treatment: Treatment = Treatment.MITIGATE,
    *,
    acceptance: RiskAcceptance | None = None,
    milestones: tuple[Milestone, ...] = (),
    finding_id: str | None = None,
    likelihood: Level = Level.MODERATE,
    impact: Level = Level.MODERATE,
) -> Risk:
    return Risk(
        id=risk_id,
        control_id=control_id,
        title="Fixture risk",
        statement="Fixture.",
        likelihood=likelihood,
        impact=impact,
        treatment=treatment,
        finding_id=finding_id,
        acceptance=acceptance,
        milestones=milestones,
    )


def assessment(
    controls: tuple[Control, ...] | None = None,
    evidence: tuple[Evidence, ...] = (),
    findings: tuple[Finding, ...] = (),
    risks: tuple[Risk, ...] = (),
    *,
    as_of: date = AS_OF,
    period_start: date | None = None,
    period_end: date | None = None,
) -> Assessment:
    return Assessment(
        system="Fixture",
        system_id="FIX-1",
        organization="Fixture Org (fictional)",
        baseline="subset",
        assessment_id="AR-TEST",
        as_of=as_of,
        period_start=period_start or date(2026, 3, 1),
        period_end=period_end or date(2026, 3, 31),
        summary="Fixture assessment.",
        controls=controls if controls is not None else (control(),),
        evidence=evidence,
        findings=findings,
        risks=risks,
    )


def write_minimal(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "assessment.yaml").write_text(
        """\
system: Fixture
system_id: FIX-1
organization: Fixture Org (fictional)
baseline: subset
assessment_id: AR-TEST
as_of: 2026-06-01
period_start: 2026-03-01
period_end: 2026-03-31
summary: Minimal fixture.
""",
        encoding="utf-8",
    )
    (directory / "catalog.yaml").write_text(
        """\
controls:
  - id: AC-2
    family: Access Control
    title: Account lifecycle
    statement: Create, review, and remove accounts.
    in_scope: true
""",
        encoding="utf-8",
    )
    (directory / "evidence.yaml").write_text(
        """\
workpapers:
  - id: WP-AC-2-01
    control_id: AC-2
    title: Sample
    owner: Priya Raman
    tested_by: Owen Blake
    date: 2026-03-11
    result: pass
    notes: Fixture workpaper.
""",
        encoding="utf-8",
    )
    (directory / "findings.yaml").write_text("findings: []\n", encoding="utf-8")
    (directory / "risks.yaml").write_text("risks: []\n", encoding="utf-8")
    return directory
