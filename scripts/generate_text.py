#!/usr/bin/env python3
"""Render human-selected AIPP sections as Markdown and reStructuredText."""

from __future__ import annotations

import argparse
from pathlib import Path

from aipp_common import ROOT, human_sections, load_objects, object_slug, statements_by_id


FORMAT = {
    "markdown": {"extension": ".md", "title": lambda text: f"# {text}", "section": lambda text: f"## {text}"},
    "restructuredtext": {
        "extension": ".rst",
        "title": lambda text: f"{text}\n{'=' * len(text)}",
        "section": lambda text: f"{text}\n{'-' * len(text)}",
    },
}


def render_statement(statement: dict, output_format: str) -> str:
    text = statement["text"]
    if statement.get("kind") != "normative":
        return text
    if output_format == "markdown":
        return f"> **Important:** {text}"
    return f".. important::\n\n   {text}"


def render_object(obj: dict, output_format: str) -> str:
    style = FORMAT[output_format]
    index = statements_by_id(obj)
    lines = [style["title"](obj["title"]), ""]
    for section in human_sections(obj):
        lines.extend([style["section"](section["title"]), ""])
        for statement_id in section.get("statement_ids", []):
            lines.extend([render_statement(index[statement_id], output_format), ""])
    return "\n".join(lines).rstrip() + "\n"


def generate(output_format: str) -> int:
    output_dir = ROOT / "generated" / output_format
    output_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for obj in load_objects():
        if not human_sections(obj):
            continue
        path = output_dir / f"{object_slug(obj)}{FORMAT[output_format]['extension']}"
        path.write_text(render_object(obj, output_format), encoding="utf-8")
        count += 1
    print(f"Generated {count} {output_format} documents in {output_dir}.")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=[*FORMAT, "all"], default="all")
    args = parser.parse_args()
    formats = FORMAT if args.format == "all" else [args.format]
    for output_format in formats:
        generate(output_format)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
