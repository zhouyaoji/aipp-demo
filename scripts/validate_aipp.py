#!/usr/bin/env python3
"""Lightweight validation for the demo AIPP object."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OBJECT_PATH = ROOT / "aipp" / "objects" / "travel-expense-policy.json"
STATE_PATH = ROOT / "aipp" / "state" / "travel-expense-policy.state.json"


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


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate() -> list[str]:
    errors: list[str] = []
    obj = load_json(OBJECT_PATH)
    state = load_json(STATE_PATH)

    missing = sorted(REQUIRED_OBJECT_FIELDS - set(obj))
    if missing:
        errors.append(f"Missing required object fields: {', '.join(missing)}")

    if state.get("object_id") != obj.get("object_id"):
        errors.append("State record object_id does not match canonical object.")
    if state.get("version") != obj.get("version"):
        errors.append("State record version does not match canonical object.")
    if state.get("current_state") != "approved":
        errors.append("Demo agent expects the current object version to be approved.")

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
                    f"Section {section.get('section_id')} references unknown statement {statement_id}."
                )

    for statement in content.get("statements", []):
        if statement.get("kind") not in {"normative", "explanatory", "example"}:
            errors.append(f"{statement.get('statement_id')} has an unsupported kind.")
        for citation_id in statement.get("citations", []):
            if citation_id not in citation_ids:
                errors.append(
                    f"{statement.get('statement_id')} references unknown citation {citation_id}."
                )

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
