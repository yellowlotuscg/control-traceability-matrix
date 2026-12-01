import pytest

from control_traceability.cli import cli, main
from control_traceability.report import GAP_MD, MATRIX_CSV, MATRIX_MD
from tests.factories import EXAMPLES, write_minimal


def test_build_writes_the_three_files(tmp_path, capsys) -> None:
    output = tmp_path / "out"
    code = main(["build", str(EXAMPLES), "-o", str(output)])
    captured = capsys.readouterr()
    assert code == 0
    assert (output / MATRIX_CSV).is_file()
    assert (output / MATRIX_MD).is_file()
    assert (output / GAP_MD).is_file()
    assert "recorded_gap" in captured.out
    assert captured.out.splitlines()[-1] == (
        "10 controls, 0 errors, 2 overdue milestones, 1 expired acceptance"
    )
    assert f"wrote {output / MATRIX_CSV}" in captured.out


def test_validate_example_passes_and_strict_does_not(capsys) -> None:
    assert main(["validate", str(EXAMPLES)]) == 0
    assert main(["validate", str(EXAMPLES), "--strict"]) == 1
    # 1 April is before the overdue dates and before the expired acceptance.
    assert main(["validate", str(EXAMPLES), "--as-of", "2026-04-01", "--strict"]) == 0
    capsys.readouterr()


def test_cli_wrapper_returns_the_exit_code() -> None:
    with pytest.raises(SystemExit) as caught:
        cli(["validate", str(EXAMPLES)])
    assert caught.value.code == 0


def test_build_still_writes_when_a_finding_names_a_bad_control(tmp_path, capsys) -> None:
    directory = write_minimal(tmp_path / "assessment")
    (directory / "findings.yaml").write_text(
        """\
findings:
  - id: F-BAD
    control_id: ZZ-1
    title: Not a control
    status: open
    severity: low
    description: Points at a control that is not in the catalog.
    identified_on: 2026-03-12
    evidence_ids: []
""",
        encoding="utf-8",
    )
    output = tmp_path / "out"
    code = main(["build", str(directory), "-o", str(output)])
    captured = capsys.readouterr()
    assert code == 1
    assert "unknown_control" in captured.out
    assert "ZZ-1" in (output / GAP_MD).read_text(encoding="utf-8")


def test_missing_directory_is_an_error(tmp_path, capsys) -> None:
    code = main(["build", str(tmp_path / "nope"), "-o", str(tmp_path / "out")])
    captured = capsys.readouterr()
    assert code == 1
    assert "not a directory" in captured.err
    assert not (tmp_path / "out").exists()
