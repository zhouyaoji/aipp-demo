#!/usr/bin/env python3
"""Collect heterogeneous authoring sources into a reviewable AIPP change proposal."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shlex
import subprocess
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from aipp_common import ROOT, safe_id


def read_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    paragraphs = []
    for paragraph in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        text = "".join(node.text or "" for node in paragraph.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        if text.strip():
            paragraphs.append(text.strip())
    return "\n\n".join(paragraphs)


def strip_markup(text: str, suffix: str) -> str:
    if suffix in {".html", ".htm"}:
        text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", "", text)
        text = re.sub(r"(?i)</?(p|div|h[1-6]|li|tr|br)[^>]*>", "\n", text)
        return html.unescape(re.sub(r"<[^>]+>", "", text))
    if suffix in {".md", ".markdown"}:
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"!?(\[([^]]+)\])\([^)]+\)", r"\2", text)
        text = re.sub(r"^\s{0,3}#{1,6}\s+", "", text, flags=re.M)
        text = re.sub(r"[*_`]", "", text)
    if suffix == ".rst":
        text = re.sub(r"^\.\.\s+\w+::.*$", "", text, flags=re.M)
        text = re.sub(r"^[-=~^`:#*+]{3,}\s*$", "", text, flags=re.M)
    return text


def fetch_confluence(source: dict) -> str:
    url = source["url"].rstrip("/") + "?expand=body.storage"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    token_env = source.get("token_env")
    if token_env:
        token = os.environ.get(token_env)
        if not token:
            raise ValueError(f"environment variable {token_env} is not set")
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        page = json.load(response)
    return strip_markup(page["body"]["storage"]["value"], ".html")


def read_source(source: dict, config_dir: Path) -> tuple[str, str]:
    if source.get("type") == "confluence":
        return fetch_confluence(source), source["url"]
    path = (config_dir / source["path"]).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    text = read_docx(path) if path.suffix.lower() == ".docx" else path.read_text(encoding=source.get("encoding", "utf-8"))
    return strip_markup(text, path.suffix.lower()), str(path)


def paragraphs(text: str) -> list[str]:
    normalized = re.sub(r"[ \t]+", " ", text.replace("\r\n", "\n"))
    return [re.sub(r"\s*\n\s*", " ", part).strip() for part in re.split(r"\n\s*\n+", normalized) if len(part.strip()) >= 20]


def make_delta(config: dict, evidence: list[dict]) -> dict:
    sections, statements, citations = [], [], []
    for source_number, item in enumerate(evidence, 1):
        source_id = safe_id(item["name"])
        citation_id = f"proposed-cite-{source_id}"
        citation = {"citation_id": citation_id, "title": item["name"], "source": item["origin"], "retrieved_at": item["retrieved_at"]}
        citations.append(citation)
        statement_ids = []
        for paragraph_number, text in enumerate(item["paragraphs"], 1):
            statement_id = f"proposed-stmt-{source_id}-{paragraph_number:03d}"
            statement_ids.append(statement_id)
            statements.append({"statement_id": statement_id, "kind": "explanatory", "text": text, "citations": [citation_id], "review": {"state": "proposed", "source_excerpt": True}})
        sections.append({"section_id": f"proposed-sec-{source_id}-{source_number:02d}", "title": item["name"], "human_render": False, "statement_ids": statement_ids})
    return {"proposal_format": "aipp-content-delta-v1", "target_object": config["target_object"], "content": {"sections": sections, "statements": statements, "citations": citations}}


def rewrite(delta: dict, command: str) -> dict:
    result = subprocess.run(shlex.split(command), input=json.dumps(delta), text=True, capture_output=True, check=True)
    rewritten = json.loads(result.stdout)
    if rewritten.get("proposal_format") != "aipp-content-delta-v1":
        raise ValueError("rewriter output is not an aipp-content-delta-v1 proposal")
    return rewritten


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="JSON collection configuration")
    parser.add_argument("--rewriter-command", help="Optional command that accepts proposal JSON on stdin and returns rewritten proposal JSON")
    args = parser.parse_args()
    config_path = args.config.resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    collected_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    evidence = []
    for source in config["sources"]:
        text, origin = read_source(source, config_path.parent)
        evidence.append({"name": source.get("name") or Path(origin).stem, "origin": origin, "retrieved_at": collected_at, "sha256": hashlib.sha256(text.encode()).hexdigest(), "paragraphs": paragraphs(text)})
    delta = make_delta(config, evidence)
    if args.rewriter_command:
        delta = rewrite(delta, args.rewriter_command)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir = ROOT / config.get("proposal_directory", "proposals") / stamp
    if output_dir.exists():
        raise FileExistsError(f"proposal directory already exists: {output_dir}")
    output_dir.mkdir(parents=True)
    (output_dir / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    (output_dir / "candidate.delta.json").write_text(json.dumps(delta, indent=2) + "\n", encoding="utf-8")
    (output_dir / "REVIEW.md").write_text("# Collection proposal\n\nReview `evidence.json` against `candidate.delta.json`. Edit or reject proposed statements, assign their final kinds and `human_render` values, then run `merge_proposal.py` with a new output filename. The canonical object is never changed by collection.\n", encoding="utf-8")
    print(f"Wrote reviewable proposal to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
