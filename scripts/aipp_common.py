"""Shared helpers for AIPP demo generators."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OBJECTS_DIR = ROOT / "aipp" / "objects"


def load_objects(objects_dir: Path = OBJECTS_DIR) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(objects_dir.glob("*.json"))]


def safe_id(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def object_slug(obj: dict) -> str:
    return safe_id(obj["title"]).removesuffix("-knowledge-source")


def human_sections(obj: dict) -> list[dict]:
    return [section for section in obj["content"]["sections"] if section.get("human_render")]


def statements_by_id(obj: dict) -> dict[str, dict]:
    return {statement["statement_id"]: statement for statement in obj["content"]["statements"]}
