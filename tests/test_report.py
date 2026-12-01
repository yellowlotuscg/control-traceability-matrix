import csv

from control_traceability.load import load_assessment
from control_traceability.report import (
    GAP_MD,
    MATRIX_CSV,
    MATRIX_MD,
    matrix_rows,
    write_reports,
)
from tests.factories import EXAMPLES


def _section(text: str, heading: str) -> str:
    chunk = text.split(f"## {heading}\n", 1)[1]
    return chunk.split("\n## ", 1)[0]


def test_example_matrix_rows_match_the_register() -> None:
    rows = {row.control_id: row for row in matrix_rows(load_assessment(EXAMPLES))}
    assert list(rows) == [
        "AC-2",
        "AC-6",
        "AU-2",
        "AU-6",
        "CM-3",
        "CM-6",
        "IA-2",
        "IR-4",
        "RA-5",
        "SI-2",
    ]
    assert rows["AC-2"].coverage == "tested"
    assert rows["AC-2"].workpaper_results == "exception"
    assert "Owen Blake" in rows["AC-2"].tested_by
    assert "2026-03-11" in rows["AC-2"].test_dates
    assert "M-AC2-1" in rows["AC-2"].overdue_milestones
    assert "M-AC2-2" not in rows["AC-2"].overdue_milestones
    assert "M-AC2-2" in rows["AC-2"].open_milestones
    assert rows["AC-6"].findings == "none"
    assert rows["AU-2"].residual_ratings == "high"
    assert rows["CM-3"].acceptance_states == "expired"
    assert "M-CM3-1" not in rows["CM-3"].overdue_milestones
    assert rows["IR-4"].acceptance_states == "current"
    assert rows["RA-5"].residual_ratings == "high"
    assert rows["SI-2"].coverage == "recorded_gap"
    assert rows["SI-2"].workpaper_ids == "none"
    assert rows["SI-2"].risk_ids == "none"


def test_reports_name_the_example_problems(tmp_path) -> None:
    assessment = load_assessment(EXAMPLES)
    write_reports(assessment, tmp_path)
    matrix = (tmp_path / MATRIX_MD).read_text(encoding="utf-8")
    gap = (tmp_path / GAP_MD).read_text(encoding="utf-8")

    assert "Not a FedRAMP certification" in matrix
    assert "Not a FedRAMP certification" in gap
    assert "| SI-2 |" in matrix
    assert "F-SI2, open" in matrix

    with (tmp_path / MATRIX_CSV).open(encoding="utf-8", newline="") as handle:
        table = list(csv.DictReader(handle))
    assert [row["control_id"] for row in table] == list(
        row.control_id for row in matrix_rows(assessment)
    )

    assert "None." in _section(gap, "Coverage holes")
    assert "F-SI2" in _section(gap, "Recorded gaps")
    assert "F-AC2" in _section(gap, "Open findings")
    assert "F-CM3" not in _section(gap, "Open findings")
    overdue = _section(gap, "Overdue milestones")
    assert "M-AC2-1" in overdue
    assert "M-RA5-1" in overdue
    assert "M-CM3-1" not in overdue
    assert "M-AC2-2" not in overdue
    assert "R-CM3" in _section(gap, "Expired acceptances")
    assert "R-IR4" not in _section(gap, "Expired acceptances")
    assert "R-IR4" in _section(gap, "Acceptances still in date")
    assert "M-CM3-1" in _section(gap, "Completed milestones")
    assert "M-AU2-1" in _section(gap, "Open milestones still in date")
    assert "None." in _section(gap, "File problems")
