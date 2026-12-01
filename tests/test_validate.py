from datetime import date, timedelta

from control_traceability.load import load_assessment
from control_traceability.models import EvidenceResult, FindingStatus, MilestoneStatus, Treatment
from control_traceability.validate import validate
from tests.factories import (
    AS_OF,
    EXAMPLES,
    acceptance,
    assessment,
    control,
    finding,
    milestone,
    risk,
    workpaper,
)


def test_example_flags_are_the_known_ones() -> None:
    issues = validate(load_assessment(EXAMPLES))
    assert [(item.severity, item.code, item.ref) for item in issues] == [
        ("flag", "expired_acceptance", "R-CM3"),
        ("flag", "overdue_poam", "M-AC2-1"),
        ("flag", "overdue_poam", "M-RA5-1"),
        ("flag", "recorded_gap", "SI-2"),
    ]


def test_clean_control_has_no_issues() -> None:
    assert validate(assessment(evidence=(workpaper(),))) == ()


def test_in_scope_control_with_nothing_is_a_coverage_hole() -> None:
    issues = validate(assessment())
    assert [(item.code, item.ref) for item in issues] == [("missing_coverage", "AC-2")]


def test_closed_finding_alone_does_not_cover_a_control() -> None:
    item = assessment(findings=(finding(status=FindingStatus.CLOSED),))
    issues = validate(item)
    assert [issue.code for issue in issues] == ["missing_coverage"]


def test_open_finding_without_a_workpaper_is_a_recorded_gap() -> None:
    issues = validate(assessment(findings=(finding(),)))
    assert [(issue.severity, issue.code, issue.ref) for issue in issues] == [
        ("flag", "recorded_gap", "AC-2")
    ]


def test_out_of_scope_control_can_be_empty() -> None:
    item = assessment(controls=(control(in_scope=False),))
    assert validate(item) == ()


def test_not_tested_is_flagged_until_something_is_performed() -> None:
    untouched = assessment(evidence=(workpaper(result=EvidenceResult.NOT_TESTED),))
    assert [issue.code for issue in validate(untouched)] == ["not_tested"]

    covered = assessment(
        evidence=(
            workpaper(result=EvidenceResult.NOT_TESTED),
            workpaper("WP-AC-2-02", result=EvidenceResult.PASS),
        )
    )
    assert validate(covered) == ()


def test_exception_needs_a_finding_on_the_same_control() -> None:
    bare = assessment(evidence=(workpaper(result=EvidenceResult.EXCEPTION),))
    assert [issue.code for issue in validate(bare)] == ["exception_without_finding"]

    closed = assessment(
        evidence=(workpaper(result=EvidenceResult.EXCEPTION),),
        findings=(finding(status=FindingStatus.CLOSED, evidence_ids=("WP-AC-2-01",)),),
    )
    assert validate(closed) == ()


def test_finding_must_name_a_real_control_and_a_real_workpaper() -> None:
    item = assessment(
        evidence=(workpaper(),),
        findings=(finding(control_id="ZZ-1", evidence_ids=("WP-MISSING",)),),
    )
    issues = validate(item)
    assert {(issue.code, issue.ref) for issue in issues} == {
        ("unknown_control", "F-AC2"),
        ("unknown_evidence", "F-AC2"),
    }


def test_workpaper_and_finding_must_be_on_the_same_control() -> None:
    item = assessment(
        controls=(control(), control("AC-6", title="Limit access to the job")),
        evidence=(workpaper(), workpaper("WP-AC-6-01", "AC-6")),
        findings=(finding(evidence_ids=("WP-AC-6-01",)),),
    )
    issues = validate(item)
    assert [issue.code for issue in issues] == ["evidence_control_mismatch"]


def test_risk_finding_must_be_on_the_same_control() -> None:
    item = assessment(
        controls=(control(), control("AC-6", title="Limit access to the job")),
        evidence=(workpaper(), workpaper("WP-AC-6-01", "AC-6")),
        findings=(finding("F-AC6", "AC-6"),),
        risks=(risk(finding_id="F-AC6"),),
    )
    issues = validate(item)
    assert [issue.code for issue in issues] == ["finding_control_mismatch"]


def test_due_date_boundary() -> None:
    yesterday = AS_OF - timedelta(days=1)
    on_time = assessment(
        evidence=(workpaper(),),
        risks=(risk(milestones=(milestone(due=AS_OF),)),),
    )
    late = assessment(
        evidence=(workpaper(),),
        risks=(risk(milestones=(milestone(due=yesterday),)),),
    )
    done = assessment(
        evidence=(workpaper(),),
        risks=(risk(milestones=(milestone(due=yesterday, status=MilestoneStatus.COMPLETE),)),),
    )
    assert validate(on_time) == ()
    assert [issue.code for issue in validate(late)] == ["overdue_poam"]
    assert "still open" in validate(late)[0].message
    assert validate(done) == ()


def test_acceptance_expiry_boundary() -> None:
    yesterday = AS_OF - timedelta(days=1)
    current = assessment(
        evidence=(workpaper(),),
        risks=(risk(treatment=Treatment.ACCEPT, acceptance=acceptance(expires_on=AS_OF)),),
    )
    lapsed = assessment(
        evidence=(workpaper(),),
        risks=(risk(treatment=Treatment.ACCEPT, acceptance=acceptance(expires_on=yesterday)),),
    )
    assert validate(current) == ()
    issues = validate(lapsed)
    assert [issue.code for issue in issues] == ["expired_acceptance"]
    assert "expired" in issues[0].message


def test_accept_needs_an_owner_and_mitigate_does_not_get_one() -> None:
    missing = assessment(
        evidence=(workpaper(),),
        risks=(risk(treatment=Treatment.ACCEPT),),
    )
    both = assessment(
        evidence=(workpaper(),),
        risks=(risk(acceptance=acceptance()),),
    )
    assert [issue.code for issue in validate(missing)] == ["acceptance_incomplete"]
    assert [issue.code for issue in validate(both)] == ["acceptance_unexpected"]


def test_reversed_test_window_is_an_error() -> None:
    item = assessment(
        evidence=(workpaper(),),
        period_start=date(2026, 4, 1),
        period_end=date(2026, 3, 1),
    )
    assert [issue.code for issue in validate(item)] == ["bad_period"]
