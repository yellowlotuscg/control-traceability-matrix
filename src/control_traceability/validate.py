from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal, Never

from control_traceability.models import (
    Assessment,
    Control,
    Coverage,
    Evidence,
    EvidenceResult,
    Finding,
    FindingStatus,
    Milestone,
    MilestoneStatus,
    Risk,
    Treatment,
)

# Flags are conditions the gap report is meant to show.
# --strict turns overdue_poam and expired_acceptance into a failed run.
# recorded_gap and not_tested stay listed either way: they are the coverage result.


@dataclass(frozen=True, slots=True)
class Issue:
    severity: Literal["error", "flag"]
    code: str
    ref: str
    message: str


@dataclass(frozen=True, slots=True)
class ControlView:
    control: Control
    evidence: tuple[Evidence, ...]
    findings: tuple[Finding, ...]
    risks: tuple[Risk, ...]


def views(assessment: Assessment) -> tuple[ControlView, ...]:
    """Group records by control, in catalog order.

    Records that name an unknown control are left out. validate() reports those.
    """
    evidence: dict[str, list[Evidence]] = {}
    findings: dict[str, list[Finding]] = {}
    risks: dict[str, list[Risk]] = {}
    for item in assessment.evidence:
        evidence.setdefault(item.control_id, []).append(item)
    for item in assessment.findings:
        findings.setdefault(item.control_id, []).append(item)
    for item in assessment.risks:
        risks.setdefault(item.control_id, []).append(item)

    return tuple(
        ControlView(
            control=control,
            evidence=tuple(evidence.get(control.id, ())),
            findings=tuple(findings.get(control.id, ())),
            risks=tuple(risks.get(control.id, ())),
        )
        for control in assessment.controls
    )


def coverage_of(view: ControlView) -> Coverage:
    """A performed workpaper covers the control, including when the result is an exception.

    not_tested does not. An open finding with no workpaper is a recorded gap.
    A closed finding alone does not cover an in-scope control.
    """
    if not view.control.in_scope:
        return Coverage.OUT_OF_SCOPE
    performed = [item for item in view.evidence if item.result is not EvidenceResult.NOT_TESTED]
    if performed:
        return Coverage.TESTED
    if view.evidence:
        return Coverage.NOT_TESTED
    if any(item.status is FindingStatus.OPEN for item in view.findings):
        return Coverage.RECORDED_GAP
    return Coverage.MISSING


def is_overdue(milestone: Milestone, as_of: date) -> bool:
    return milestone.status is MilestoneStatus.OPEN and milestone.due < as_of


def is_expired(risk: Risk, as_of: date) -> bool:
    if risk.acceptance is None:
        return False
    return risk.acceptance.expires_on < as_of


def validate(assessment: Assessment) -> tuple[Issue, ...]:
    issues: list[Issue] = []
    issues.extend(_period(assessment))
    catalog = {control.id: control for control in assessment.controls}
    issues.extend(_references(assessment, set(catalog)))
    for view in views(assessment):
        issues.extend(_coverage_issue(view))
    issues.extend(_exceptions(assessment, set(catalog)))
    issues.extend(_treatments(assessment))
    return tuple(sorted(issues, key=_sort_key))


def _period(assessment: Assessment) -> list[Issue]:
    if assessment.period_end < assessment.period_start:
        return [
            Issue(
                severity="error",
                code="bad_period",
                ref=assessment.assessment_id,
                message=(
                    f"period_end {assessment.period_end.isoformat()} is before "
                    f"period_start {assessment.period_start.isoformat()}"
                ),
            )
        ]
    return []


def _references(assessment: Assessment, catalog_ids: set[str]) -> list[Issue]:
    issues: list[Issue] = []
    evidence_by_id = {item.id: item for item in assessment.evidence}
    findings_by_id = {item.id: item for item in assessment.findings}

    for item in assessment.evidence:
        if item.control_id not in catalog_ids:
            issues.append(
                Issue(
                    severity="error",
                    code="unknown_control",
                    ref=item.id,
                    message=(
                        f"workpaper {item.id} references {item.control_id}, "
                        "which is not in the catalog"
                    ),
                )
            )
    for finding in assessment.findings:
        if finding.control_id not in catalog_ids:
            issues.append(
                Issue(
                    severity="error",
                    code="unknown_control",
                    ref=finding.id,
                    message=(
                        f"finding {finding.id} references {finding.control_id}, "
                        "which is not in the catalog"
                    ),
                )
            )
        for evidence_id in finding.evidence_ids:
            evidence = evidence_by_id.get(evidence_id)
            if evidence is None:
                issues.append(
                    Issue(
                        severity="error",
                        code="unknown_evidence",
                        ref=finding.id,
                        message=(
                            f"finding {finding.id} references workpaper {evidence_id}, "
                            "which is not in the file"
                        ),
                    )
                )
                continue
            if evidence.control_id != finding.control_id:
                issues.append(
                    Issue(
                        severity="error",
                        code="evidence_control_mismatch",
                        ref=finding.id,
                        message=(
                            f"finding {finding.id} is on {finding.control_id} but "
                            f"workpaper {evidence.id} is on {evidence.control_id}"
                        ),
                    )
                )
    for risk in assessment.risks:
        if risk.control_id not in catalog_ids:
            issues.append(
                Issue(
                    severity="error",
                    code="unknown_control",
                    ref=risk.id,
                    message=(
                        f"risk {risk.id} references {risk.control_id}, which is not in the catalog"
                    ),
                )
            )
        if risk.finding_id is None:
            continue
        finding = findings_by_id.get(risk.finding_id)
        if finding is None:
            issues.append(
                Issue(
                    severity="error",
                    code="unknown_finding",
                    ref=risk.id,
                    message=(
                        f"risk {risk.id} references finding {risk.finding_id}, "
                        "which is not in the file"
                    ),
                )
            )
            continue
        if finding.control_id != risk.control_id:
            issues.append(
                Issue(
                    severity="error",
                    code="finding_control_mismatch",
                    ref=risk.id,
                    message=(
                        f"risk {risk.id} is on {risk.control_id} but "
                        f"finding {finding.id} is on {finding.control_id}"
                    ),
                )
            )
    return issues


def _coverage_issue(view: ControlView) -> list[Issue]:
    control = view.control
    state = coverage_of(view)
    match state:
        case Coverage.OUT_OF_SCOPE | Coverage.TESTED:
            return []
        case Coverage.NOT_TESTED:
            ids = ", ".join(item.id for item in view.evidence)
            return [
                Issue(
                    severity="flag",
                    code="not_tested",
                    ref=control.id,
                    message=f"{control.id} has workpapers but none were performed ({ids})",
                )
            ]
        case Coverage.RECORDED_GAP:
            ids = ", ".join(item.id for item in view.findings if item.status is FindingStatus.OPEN)
            return [
                Issue(
                    severity="flag",
                    code="recorded_gap",
                    ref=control.id,
                    message=(
                        f"{control.id} ({control.title}) has open finding {ids} and no workpaper"
                    ),
                )
            ]
        case Coverage.MISSING:
            return [
                Issue(
                    severity="error",
                    code="missing_coverage",
                    ref=control.id,
                    message=(
                        f"{control.id} ({control.title}) is in scope and has no workpaper "
                        "and no open finding"
                    ),
                )
            ]
        case _ as other:
            _never(other)


def _exceptions(assessment: Assessment, catalog_ids: set[str]) -> list[Issue]:
    issues: list[Issue] = []
    for item in assessment.evidence:
        if item.result is not EvidenceResult.EXCEPTION:
            continue
        if item.control_id not in catalog_ids:
            continue
        recorded = any(finding.control_id == item.control_id for finding in assessment.findings)
        if not recorded:
            issues.append(
                Issue(
                    severity="error",
                    code="exception_without_finding",
                    ref=item.id,
                    message=(
                        f"workpaper {item.id} for {item.control_id} is an exception "
                        "and no finding records it"
                    ),
                )
            )
    return issues


def _treatments(assessment: Assessment) -> list[Issue]:
    issues: list[Issue] = []
    for risk in assessment.risks:
        issues.extend(_treatment(risk, assessment.as_of))
        for milestone in risk.milestones:
            if is_overdue(milestone, assessment.as_of):
                issues.append(
                    Issue(
                        severity="flag",
                        code="overdue_poam",
                        ref=milestone.id,
                        message=(
                            f"{milestone.id} on {risk.id} ({risk.control_id}) "
                            f"was due {milestone.due.isoformat()} and is still open"
                        ),
                    )
                )
    return issues


def _treatment(risk: Risk, as_of: date) -> list[Issue]:
    match risk.treatment:
        case Treatment.MITIGATE:
            if risk.acceptance is None:
                return []
            return [
                Issue(
                    severity="error",
                    code="acceptance_unexpected",
                    ref=risk.id,
                    message=(
                        f"{risk.id} is mitigated and also has an acceptance; pick one treatment"
                    ),
                )
            ]
        case Treatment.ACCEPT:
            if risk.acceptance is None:
                return [
                    Issue(
                        severity="error",
                        code="acceptance_incomplete",
                        ref=risk.id,
                        message=f"{risk.id} is accepted and needs an owner and an expiry date",
                    )
                ]
            if is_expired(risk, as_of):
                return [
                    Issue(
                        severity="flag",
                        code="expired_acceptance",
                        ref=risk.id,
                        message=(
                            f"{risk.id} ({risk.control_id}) acceptance by "
                            f"{risk.acceptance.owner} expired "
                            f"{risk.acceptance.expires_on.isoformat()}"
                        ),
                    )
                ]
            return []
        case _ as other:
            _never(other)


def _sort_key(issue: Issue) -> tuple[int, str, str, str]:
    rank = 0 if issue.severity == "error" else 1
    return (rank, issue.code, issue.ref, issue.message)


def _never(value: Never) -> Never:
    raise AssertionError(f"unhandled value: {value!r}")
