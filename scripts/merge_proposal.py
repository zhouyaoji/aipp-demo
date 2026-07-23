#!/usr/bin/env python3
"""Merge a reviewed content delta into a new AIPP source object."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path


def ids(items: list[dict], key: str) -> set[str]:
    return {item[key] for item in items}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("proposal", type=Path)
    parser.add_argument("output", type=Path, help="A new filename; existing files are refused")
    parser.add_argument("--version", required=True, help="Version for the new source object")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    base = json.loads(args.base.read_text(encoding="utf-8"))
    delta = json.loads(args.proposal.read_text(encoding="utf-8"))
    if delta.get("proposal_format") != "aipp-content-delta-v1":
        raise ValueError("unsupported proposal format")
    if delta["target_object"] != base["object_id"]:
        raise ValueError("proposal target_object does not match base object_id")
    merged = copy.deepcopy(base)
    merged["version"] = args.version
    merged["approval"] = {"state_at_publication": "draft"}
    merged["signature"] = {"status": "unsigned", "reason": "merged proposal requires review and approval"}
    for collection, key in (("sections", "section_id"), ("statements", "statement_id"), ("citations", "citation_id")):
        current = merged["content"].setdefault(collection, [])
        incoming = delta["content"].get(collection, [])
        collisions = ids(current, key) & ids(incoming, key)
        if collisions:
            raise ValueError(f"duplicate {collection} IDs: {', '.join(sorted(collisions))}")
        current.extend(incoming)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote merged draft to {args.output}; canonical source was not modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
