#!/usr/bin/env python3
"""Generate concise human-oriented DITA from the canonical AIPP source."""

from __future__ import annotations

import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree, indent


ROOT = Path(__file__).resolve().parents[1]
OBJECT_PATH = ROOT / "aipp" / "objects" / "travel-expense-policy.json"
OUTPUT_DIR = ROOT / "generated" / "dita"


def load_object() -> dict:
    return json.loads(OBJECT_PATH.read_text(encoding="utf-8"))


def safe_id(value: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in value.lower()).strip("-")


def write_xml(path: Path, root: Element, doctype: str) -> None:
    indent(root, space="  ")
    xml_text = ElementTree(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        handle.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
        handle.write(f"{doctype}\n".encode("utf-8"))
        xml_text.write(handle, encoding="utf-8", xml_declaration=False)
        handle.write(b"\n")


def build_topic(obj: dict, section: dict, statements_by_id: dict[str, dict]) -> str:
    topic_id = safe_id(section["section_id"])
    topic = Element("topic", id=topic_id)
    title = SubElement(topic, "title")
    title.text = section["title"]
    body = SubElement(topic, "body")

    for statement_id in section.get("statement_ids", []):
        statement = statements_by_id[statement_id]
        if statement.get("kind") == "explanatory":
            paragraph = SubElement(body, "p")
            paragraph.text = statement["text"]
            continue

        note = SubElement(body, "note", type="important")
        note.text = statement["text"]

    filename = f"{topic_id}.dita"
    write_xml(
        OUTPUT_DIR / filename,
        topic,
        '<!DOCTYPE topic PUBLIC "-//OASIS//DTD DITA Topic//EN" "topic.dtd">',
    )
    return filename


def build_map(obj: dict, topic_files: list[str]) -> None:
    ditamap = Element("map")
    title = SubElement(ditamap, "title")
    title.text = obj["title"]
    for filename in topic_files:
        SubElement(ditamap, "topicref", href=filename)
    write_xml(
        OUTPUT_DIR / "travel-expense-policy.ditamap",
        ditamap,
        '<!DOCTYPE map PUBLIC "-//OASIS//DTD DITA Map//EN" "map.dtd">',
    )


def main() -> int:
    obj = load_object()
    statements_by_id = {
        statement["statement_id"]: statement
        for statement in obj["content"]["statements"]
    }
    human_sections = [
        section for section in obj["content"]["sections"] if section.get("human_render")
    ]

    topic_files = [build_topic(obj, section, statements_by_id) for section in human_sections]
    build_map(obj, topic_files)

    print(f"Generated {len(topic_files)} DITA topics and 1 DITA map in {OUTPUT_DIR}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
