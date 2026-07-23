#!/usr/bin/env python3
"""Generate concise human-oriented DITA from canonical AIPP source objects."""

from __future__ import annotations

from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement, indent

from aipp_common import ROOT, human_sections, load_objects, object_slug, statements_by_id

OUTPUT_DIR = ROOT / "generated" / "dita"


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
    topic_id = f"{object_slug(obj)}-{section['section_id']}"
    topic = Element("topic", id=topic_id)
    title = SubElement(topic, "title")
    title.text = section["title"]
    body = SubElement(topic, "body")

    for statement_id in section.get("statement_ids", []):
        statement = statements_by_id[statement_id]
        if statement.get("kind") in {"concept", "explanatory"}:
            paragraph = SubElement(body, "p")
            paragraph.text = statement["text"]
            continue

        note_type = "important" if statement.get("kind") == "normative" else "note"
        note = SubElement(body, "note", type=note_type)
        note.text = statement["text"]

    filename = f"{topic_id}.dita"
    write_xml(
        OUTPUT_DIR / filename,
        topic,
        '<!DOCTYPE topic PUBLIC "-//OASIS//DTD DITA Topic//EN" "topic.dtd">',
    )
    return filename


def build_map(obj: dict, topic_files: list[str]) -> str:
    filename = f"{object_slug(obj)}.ditamap"
    ditamap = Element("map")
    title = SubElement(ditamap, "title")
    title.text = obj["title"]
    for topic_file in topic_files:
        SubElement(ditamap, "topicref", href=topic_file)
    write_xml(
        OUTPUT_DIR / filename,
        ditamap,
        '<!DOCTYPE map PUBLIC "-//OASIS//DTD DITA Map//EN" "map.dtd">',
    )
    return filename


def main() -> int:
    generated_topics = 0
    generated_maps = 0

    for obj in load_objects():
        statement_index = statements_by_id(obj)
        sections = human_sections(obj)
        if not sections:
            continue

        topic_files = [
            build_topic(obj, section, statement_index) for section in sections
        ]
        build_map(obj, topic_files)
        generated_topics += len(topic_files)
        generated_maps += 1

    print(f"Generated {generated_topics} DITA topics and {generated_maps} DITA maps in {OUTPUT_DIR}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
