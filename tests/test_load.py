import pytest

from control_traceability.load import LoadError, load_assessment
from tests.factories import EXAMPLES, write_minimal


def test_example_loads_the_documented_subset() -> None:
    assessment = load_assessment(EXAMPLES)
    assert [item.id for item in assessment.controls] == [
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
    assert all(item.in_scope for item in assessment.controls)
    assert assessment.as_of.isoformat() == "2026-06-01"
    assert assessment.organization == "City of Harborline (fictional)"
    assert len(assessment.evidence) == 9
    assert len(assessment.findings) == 6
    assert len(assessment.risks) == 5
    assert "invented" in assessment.summary


def test_minimal_directory_loads(tmp_path) -> None:
    assessment = load_assessment(write_minimal(tmp_path))
    assert assessment.system_id == "FIX-1"
    assert assessment.controls[0].id == "AC-2"
    assert assessment.findings == ()
    assert assessment.risks == ()


def test_missing_file(tmp_path) -> None:
    write_minimal(tmp_path)
    (tmp_path / "catalog.yaml").unlink()
    with pytest.raises(LoadError, match="missing catalog.yaml"):
        load_assessment(tmp_path)


def test_missing_directory(tmp_path) -> None:
    with pytest.raises(LoadError, match="not a directory"):
        load_assessment(tmp_path / "nope")


def test_unknown_field(tmp_path) -> None:
    write_minimal(tmp_path)
    text = (tmp_path / "catalog.yaml").read_text(encoding="utf-8")
    text = text.replace("in_scope: true", "in_scope: true\n    owner: someone")
    (tmp_path / "catalog.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(LoadError, match="unknown field owner"):
        load_assessment(tmp_path)


def test_bad_result_value(tmp_path) -> None:
    write_minimal(tmp_path)
    text = (tmp_path / "evidence.yaml").read_text(encoding="utf-8")
    (tmp_path / "evidence.yaml").write_text(
        text.replace("result: pass", "result: passed"),
        encoding="utf-8",
    )
    with pytest.raises(LoadError, match="result must be one of"):
        load_assessment(tmp_path)


def test_duplicate_control_id(tmp_path) -> None:
    write_minimal(tmp_path)
    text = (tmp_path / "catalog.yaml").read_text(encoding="utf-8")
    extra = text.split("controls:\n", 1)[1]
    (tmp_path / "catalog.yaml").write_text(text + extra, encoding="utf-8")
    with pytest.raises(LoadError, match="duplicate id AC-2"):
        load_assessment(tmp_path)
