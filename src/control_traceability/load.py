from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml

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


class LoadError(Exception):
    """The assessment directory is missing a file, or a field is the wrong shape."""


_FILES = (
    "assessment.yaml",
    "catalog.yaml",
    "evidence.yaml",
    "findings.yaml",
    "risks.yaml",
)


def load_assessment(directory: Path) -> Assessment:
    directory = Path(directory)
    if not directory.is_dir():
        raise LoadError(f"{directory} is not a directory")

    loaded = {name: _read_yaml(directory / name) for name in _FILES}
    assessment = _assessment(loaded["assessment.yaml"])
    controls = _controls(loaded["catalog.yaml"])
    evidence = _evidence(loaded["evidence.yaml"])
    findings = _findings(loaded["findings.yaml"])
    risks = _risks(loaded["risks.yaml"])
    return Assessment(
        **assessment,
        controls=tuple(controls),
        evidence=tuple(evidence),
        findings=tuple(findings),
        risks=tuple(risks),
    )


def _read_yaml(path: Path) -> Any:
    if not path.is_file():
        raise LoadError(f"missing {path.name} in {path.parent}")
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise LoadError(f"{path.name} is not valid YAML: {exc}") from exc


def _assessment(raw: Any) -> dict[str, Any]:
    data = _mapping(raw, "assessment.yaml")
    _keys(
        data,
        where="assessment.yaml",
        required={
            "system",
            "system_id",
            "organization",
            "baseline",
            "assessment_id",
            "as_of",
            "period_start",
            "period_end",
            "summary",
        },
    )
    return {
        "system": _text(data, "system", "assessment.yaml"),
        "system_id": _ident(data, "system_id", "assessment.yaml"),
        "organization": _text(data, "organization", "assessment.yaml"),
        "baseline": _text(data, "baseline", "assessment.yaml"),
        "assessment_id": _ident(data, "assessment_id", "assessment.yaml"),
        "as_of": _date(data["as_of"], "assessment.yaml.as_of"),
        "period_start": _date(data["period_start"], "assessment.yaml.period_start"),
        "period_end": _date(data["period_end"], "assessment.yaml.period_end"),
        "summary": _text(data, "summary", "assessment.yaml"),
    }


def _controls(raw: Any) -> list[Control]:
    data = _mapping(raw, "catalog.yaml")
    _keys(data, where="catalog.yaml", required={"controls"})
    controls = [
        _control(item, f"catalog.yaml controls[{index}]")
        for index, item in enumerate(_seq(data, "controls", "catalog.yaml"))
    ]
    _unique([control.id for control in controls], where="catalog.yaml")
    return controls


def _control(raw: Any, where: str) -> Control:
    data = _mapping(raw, where)
    _keys(data, where=where, required={"id", "family", "title", "statement", "in_scope"})
    return Control(
        id=_ident(data, "id", where),
        family=_text(data, "family", where),
        title=_text(data, "title", where),
        statement=_text(data, "statement", where),
        in_scope=_bool(data, "in_scope", where),
    )


def _evidence(raw: Any) -> list[Evidence]:
    data = _mapping(raw, "evidence.yaml")
    _keys(data, where="evidence.yaml", required={"workpapers"})
    items = [
        _workpaper(item, f"evidence.yaml workpapers[{index}]")
        for index, item in enumerate(_seq(data, "workpapers", "evidence.yaml"))
    ]
    _unique([item.id for item in items], where="evidence.yaml")
    return items


def _workpaper(raw: Any, where: str) -> Evidence:
    data = _mapping(raw, where)
    _keys(
        data,
        where=where,
        required={"id", "control_id", "title", "owner", "tested_by", "date", "result", "notes"},
    )
    return Evidence(
        id=_ident(data, "id", where),
        control_id=_ident(data, "control_id", where),
        title=_text(data, "title", where),
        owner=_text(data, "owner", where),
        tested_by=_text(data, "tested_by", where),
        date=_date(data["date"], f"{where}.date"),
        result=_enum(EvidenceResult, data["result"], f"{where}.result"),
        notes=_text(data, "notes", where),
    )


def _findings(raw: Any) -> list[Finding]:
    data = _mapping(raw, "findings.yaml")
    _keys(data, where="findings.yaml", required={"findings"})
    items = [
        _finding(item, f"findings.yaml findings[{index}]")
        for index, item in enumerate(_seq(data, "findings", "findings.yaml"))
    ]
    _unique([item.id for item in items], where="findings.yaml")
    return items


def _finding(raw: Any, where: str) -> Finding:
    data = _mapping(raw, where)
    _keys(
        data,
        where=where,
        required={
            "id",
            "control_id",
            "title",
            "status",
            "severity",
            "description",
            "identified_on",
        },
        optional={"evidence_ids"},
    )
    evidence_ids = data.get("evidence_ids", [])
    ids_are_strings = isinstance(evidence_ids, list) and all(
        isinstance(item, str) for item in evidence_ids
    )
    if not ids_are_strings:
        raise LoadError(f"{where}.evidence_ids must be a list of ids")
    if any(not item.strip() or any(char.isspace() for char in item) for item in evidence_ids):
        raise LoadError(f"{where}.evidence_ids cannot contain blank ids")
    return Finding(
        id=_ident(data, "id", where),
        control_id=_ident(data, "control_id", where),
        title=_text(data, "title", where),
        status=_enum(FindingStatus, data["status"], f"{where}.status"),
        severity=_enum(Level, data["severity"], f"{where}.severity"),
        description=_text(data, "description", where),
        identified_on=_date(data["identified_on"], f"{where}.identified_on"),
        evidence_ids=tuple(evidence_ids),
    )


def _risks(raw: Any) -> list[Risk]:
    data = _mapping(raw, "risks.yaml")
    _keys(data, where="risks.yaml", required={"risks"})
    items = [
        _risk(item, f"risks.yaml risks[{index}]")
        for index, item in enumerate(_seq(data, "risks", "risks.yaml"))
    ]
    _unique([item.id for item in items], where="risks.yaml")
    milestone_ids = [milestone.id for risk in items for milestone in risk.milestones]
    _unique(milestone_ids, where="risks.yaml milestones")
    return items


def _risk(raw: Any, where: str) -> Risk:
    data = _mapping(raw, where)
    _keys(
        data,
        where=where,
        required={
            "id",
            "control_id",
            "title",
            "statement",
            "likelihood",
            "impact",
            "treatment",
        },
        optional={"finding_id", "acceptance", "milestones"},
    )
    milestones = data.get("milestones", [])
    if not isinstance(milestones, list):
        raise LoadError(f"{where}.milestones must be a list")
    return Risk(
        id=_ident(data, "id", where),
        control_id=_ident(data, "control_id", where),
        title=_text(data, "title", where),
        statement=_text(data, "statement", where),
        likelihood=_enum(Level, data["likelihood"], f"{where}.likelihood"),
        impact=_enum(Level, data["impact"], f"{where}.impact"),
        treatment=_enum(Treatment, data["treatment"], f"{where}.treatment"),
        finding_id=_optional_ident(data, "finding_id", where),
        acceptance=_acceptance(data.get("acceptance"), f"{where}.acceptance"),
        milestones=tuple(
            _milestone(item, f"{where}.milestones[{index}]")
            for index, item in enumerate(milestones)
        ),
    )


def _acceptance(raw: Any, where: str) -> RiskAcceptance | None:
    if raw is None:
        return None
    data = _mapping(raw, where)
    _keys(data, where=where, required={"owner", "expires_on", "rationale"})
    return RiskAcceptance(
        owner=_text(data, "owner", where),
        expires_on=_date(data["expires_on"], f"{where}.expires_on"),
        rationale=_text(data, "rationale", where),
    )


def _milestone(raw: Any, where: str) -> Milestone:
    data = _mapping(raw, where)
    _keys(data, where=where, required={"id", "action", "owner", "due", "status"})
    return Milestone(
        id=_ident(data, "id", where),
        action=_text(data, "action", where),
        owner=_text(data, "owner", where),
        due=_date(data["due"], f"{where}.due"),
        status=_enum(MilestoneStatus, data["status"], f"{where}.status"),
    )


def _mapping(raw: Any, where: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise LoadError(f"{where} must be a mapping")
    return raw


def _keys(
    data: dict[str, Any],
    *,
    where: str,
    required: set[str],
    optional: set[str] | None = None,
) -> None:
    allowed = required | (optional or set())
    missing = required - set(data)
    unknown = set(data) - allowed
    if missing:
        raise LoadError(f"{where}: missing {', '.join(sorted(missing))}")
    if unknown:
        raise LoadError(f"{where}: unknown field {', '.join(sorted(unknown))}")


def _seq(data: dict[str, Any], key: str, where: str) -> list[Any]:
    value = data[key]
    if not isinstance(value, list):
        raise LoadError(f"{where}.{key} must be a list")
    return value


def _text(data: dict[str, Any], key: str, where: str) -> str:
    value = data[key]
    if not isinstance(value, str) or not value.strip():
        raise LoadError(f"{where}.{key} must be text")
    return value.strip()


def _ident(data: dict[str, Any], key: str, where: str) -> str:
    value = _text(data, key, where)
    if any(char.isspace() for char in value):
        raise LoadError(f"{where}.{key} cannot contain whitespace")
    return value


def _optional_ident(data: dict[str, Any], key: str, where: str) -> str | None:
    if key not in data or data[key] is None:
        return None
    return _ident(data, key, where)


def _bool(data: dict[str, Any], key: str, where: str) -> bool:
    value = data[key]
    if not isinstance(value, bool):
        raise LoadError(f"{where}.{key} must be true or false")
    return value


def _date(value: Any, where: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise LoadError(f"{where} must be YYYY-MM-DD") from exc
    raise LoadError(f"{where} must be YYYY-MM-DD")


def _enum[T: StrEnum](enum_type: type[T], value: Any, where: str) -> T:
    allowed = ", ".join(item.value for item in enum_type)
    if isinstance(value, bool) or not isinstance(value, str):
        raise LoadError(f"{where} must be one of {allowed}")
    try:
        return enum_type(value)
    except ValueError as exc:
        raise LoadError(f"{where} must be one of {allowed}") from exc


def _unique(ids: list[str], *, where: str) -> None:
    seen: set[str] = set()
    for item in ids:
        if item in seen:
            raise LoadError(f"{where}: duplicate id {item}")
        seen.add(item)
