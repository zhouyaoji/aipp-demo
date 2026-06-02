#!/usr/bin/env python3
"""Lightweight validation for the demo AIPP source objects."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OBJECTS_DIR = ROOT / "aipp" / "objects"
STATE_DIR = ROOT / "aipp" / "state"


REQUIRED_OBJECT_FIELDS = {
    "object_id",
    "version",
    "type",
    "title",
    "publisher",
    "profile",
    "approval",
    "provenance",
    "content",
    "renderings",
    "signature",
}

SUPPORTED_STATEMENT_KINDS = {
    "concept",
    "environment",
    "example",
    "explanatory",
    "instruction",
    "normative",
    "reference",
    "support_case",
    "troubleshooting",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_state_records() -> list[dict]:
    return [load_json(path) for path in sorted(STATE_DIR.glob("*.state.json"))]


def matching_state(obj: dict, states: list[dict]) -> dict | None:
    for state in states:
        if state.get("object_id") == obj.get("object_id") and state.get("version") == obj.get("version"):
            return state
    return None


def validate_object(path: Path, states: list[dict]) -> list[str]:
    errors: list[str] = []
    obj = load_json(path)
    label = path.name

    missing = sorted(REQUIRED_OBJECT_FIELDS - set(obj))
    if missing:
        errors.append(f"{label}: missing required object fields: {', '.join(missing)}")

    state = matching_state(obj, states)
    if not state:
        errors.append(f"{label}: no matching state record for object_id and version.")
    elif state.get("current_state") != "approved":
        errors.append(f"{label}: demo agent expects current_state to be approved.")

    content = obj.get("content", {})
    statement_ids = {
        statement.get("statement_id")
        for statement in content.get("statements", [])
        if statement.get("statement_id")
    }
    citation_ids = {
        citation.get("citation_id")
        for citation in content.get("citations", [])
        if citation.get("citation_id")
    }

    for section in content.get("sections", []):
        for statement_id in section.get("statement_ids", []):
            if statement_id not in statement_ids:
                errors.append(
                    f"{label}: section {section.get('section_id')} references unknown statement {statement_id}."
                )

    for statement in content.get("statements", []):
        statement_id = statement.get("statement_id", "<missing>")
        if statement.get("kind") not in SUPPORTED_STATEMENT_KINDS:
            errors.append(f"{label}: {statement_id} has an unsupported kind.")
        if not statement.get("text"):
            errors.append(f"{label}: {statement_id} is missing text.")
        for citation_id in statement.get("citations", []):
            if citation_id not in citation_ids:
                errors.append(f"{label}: {statement_id} references unknown citation {citation_id}.")

    return errors


def validate() -> list[str]:
    states = load_state_records()
    errors: list[str] = []
    object_paths = sorted(OBJECTS_DIR.glob("*.json"))
    if not object_paths:
        return ["No AIPP object files found."]

    for path in object_paths:
        errors.extend(validate_object(path, states))
    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("AIPP demo validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("AIPP demo validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
