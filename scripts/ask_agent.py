#!/usr/bin/env python3
"""Tiny source-aware agent for the AIPP demo.

The point is not to mimic an LLM. The point is to show the retrieval contract:
the agent reads approved canonical AIPP source objects, not generated human docs.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OBJECTS_DIR = ROOT / "aipp" / "objects"
STATE_DIR = ROOT / "aipp" / "state"


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "because",
    "can",
    "do",
    "for",
    "have",
    "help",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "my",
    "of",
    "on",
    "or",
    "the",
    "this",
    "to",
    "use",
    "what",
    "when",
    "with",
}

DOMAIN_TERMS = {
    "first class": ["first", "fare_class", "airfare"],
    "overnight": ["overnight", "flight_timing"],
    "premium economy": ["premium", "economy", "airfare"],
    "hotel": ["hotel", "lodging", "conference_hotel"],
    "lodging": ["lodging", "hotel", "city lodging limit"],
    "conference": ["conference", "conference_hotel"],
    "receipt": ["receipt", "receipts"],
    "submit": ["submit", "submitted", "calendar days"],
    "foreign": ["foreign", "currency", "non_usd"],
    "cancel": ["cancel", "cancels", "cancellation"],
    "missing spans": ["missing", "spans", "memory limiter", "queue", "kubernetes"],
    "memory limiter": ["memory_limiter", "memory", "limiter", "limit_mib", "kubernetes"],
    "http 407": ["407", "proxy", "proxy_url", "no_proxy", "authentication"],
    "proxy": ["proxy", "proxy_url", "no_proxy", "connect", "corporate proxy"],
    "tls": ["tls", "certificate", "x509", "ca", "trust", "handshake"],
    "rhel": ["rhel", "rhel-8", "red hat", "ca-trust", "fips"],
    "air gapped": ["air-gapped", "private registry", "mirror", "helm", "image"],
    "air-gapped": ["air-gapped", "private registry", "mirror", "helm", "image"],
    "openshift": ["openshift", "restricted-v2", "security context"],
    "eks": ["eks", "irsa", "iam", "aws metadata"],
}

KIND_BOOSTS = {
    "troubleshooting": 6,
    "support_case": 5,
    "environment": 4,
    "reference": 3,
    "normative": 3,
    "instruction": 2,
    "concept": 1,
    "explanatory": 1,
    "example": 1,
}


@dataclass
class SourceObject:
    obj: dict
    state: dict
    citations_by_id: dict[str, dict]


@dataclass
class Match:
    score: int
    source: SourceObject
    statement: dict


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9_\\-]+", text.lower())
        if token not in STOPWORDS and len(token) > 1
    }


def flatten(value: object) -> str:
    if isinstance(value, dict):
        return " ".join(f"{key} {flatten(item)}" for key, item in value.items())
    if isinstance(value, list):
        return " ".join(flatten(item) for item in value)
    return str(value)


def expanded_query_terms(question: str) -> set[str]:
    query = tokens(question)
    lowered = question.lower()
    for phrase, expansions in DOMAIN_TERMS.items():
        if phrase in lowered:
            query.update(tokens(" ".join(expansions)))
    return query


def load_approved_sources() -> list[SourceObject]:
    sources: list[SourceObject] = []
    for object_path in sorted(OBJECTS_DIR.glob("*.json")):
        obj = load_json(object_path)
        state_candidates = sorted(STATE_DIR.glob("*.state.json"))
        state = next(
            (
                load_json(path)
                for path in state_candidates
                if load_json(path).get("object_id") == obj.get("object_id")
                and load_json(path).get("version") == obj.get("version")
            ),
            None,
        )
        if not state or state.get("current_state") != "approved":
            continue
        citations_by_id = {
            citation["citation_id"]: citation
            for citation in obj.get("content", {}).get("citations", [])
        }
        sources.append(SourceObject(obj=obj, state=state, citations_by_id=citations_by_id))
    return sources


def score_statement(question_terms: set[str], statement: dict) -> int:
    searchable = " ".join(
        [
            statement.get("text", ""),
            statement.get("kind", ""),
            flatten(statement.get("applies_when", {})),
            flatten(statement.get("symptoms", [])),
            flatten(statement.get("likely_causes", [])),
            flatten(statement.get("exception", {})),
        ]
    )
    statement_terms = tokens(searchable)
    overlap = len(question_terms & statement_terms)
    if overlap == 0:
        return 0

    score = overlap * 4
    score += KIND_BOOSTS.get(statement.get("kind"), 0)

    if statement.get("symptoms"):
        score += 2
    if statement.get("likely_causes"):
        score += 2
    if statement.get("exception"):
        score += 1
    return score


def answer(question: str) -> str:
    sources = load_approved_sources()
    if not sources:
        return "No approved canonical AIPP source objects are available."

    question_terms = expanded_query_terms(question)
    matches: list[Match] = []
    for source in sources:
        for statement in source.obj.get("content", {}).get("statements", []):
            score = score_statement(question_terms, statement)
            if score > 0:
                matches.append(Match(score=score, source=source, statement=statement))

    best = sorted(matches, key=lambda item: item.score, reverse=True)[:5]
    if not best:
        return "I could not find a matching approved statement in the canonical AIPP source."

    lines = [
        "Answering from approved canonical AIPP source before human rendering.",
        "",
        "Most relevant source statements:",
    ]

    for match in best:
        source = match.source
        statement = match.statement
        label = statement["kind"].upper()
        lines.append(
            f"- [{label}] {statement['text']} "
            f"({statement['statement_id']} from {source.obj['title']})"
        )
        lines.append(
            f"  Source: {source.obj['object_id']}@{source.obj['version']} "
            f"({source.state['current_state']})"
        )
        if statement.get("applies_when"):
            lines.append(f"  Applies when: {json.dumps(statement['applies_when'], sort_keys=True)}")
        if statement.get("symptoms"):
            lines.append(f"  Symptoms: {', '.join(statement['symptoms'])}")
        if statement.get("likely_causes"):
            lines.append(f"  Likely causes: {', '.join(statement['likely_causes'])}")
        if statement.get("exception"):
            lines.append(f"  Exception: {statement['exception']['allowed_when']}")
        if statement.get("citations"):
            citation_titles = [
                source.citations_by_id[citation_id]["title"]
                for citation_id in statement["citations"]
                if citation_id in source.citations_by_id
            ]
            lines.append(f"  Citations: {', '.join(citation_titles)}")

    lines.extend(["", "Plain-language result:", synthesize_plain_language(best)])
    return "\n".join(lines)


def synthesize_plain_language(matches: list[Match]) -> str:
    texts = [match.statement["text"] for match in matches]
    joined = " ".join(texts).lower()
    top_statement = matches[0].statement
    top_joined = " ".join(
        [
            top_statement.get("text", ""),
            flatten(top_statement.get("symptoms", [])),
            flatten(top_statement.get("applies_when", {})),
        ]
    ).lower()

    if "missing" in top_joined and "spans" in top_joined:
        return (
            "This looks like a Kubernetes memory limiter or queue sizing issue. Lower "
            "memory_limiter.limit_mib to about 65 percent of the container limit, reduce "
            "batch.send_batch_size to 512, inspect queue utilization, then restart the Collector."
        )
    if "air-gapped" in top_joined:
        return (
            "For an air-gapped install, mirror the Collector image, Helm chart, and CA bundle "
            "into the private registry before installing."
        )
    if "tls" in top_joined or "x509" in top_joined or "rhel 8" in top_joined:
        return (
            "Install the corporate root CA into the host trust store, run the trust-store update, "
            "check FIPS-compatible proxy certificates, and restart telemetryhub-collector."
        )
    if "http 407" in top_joined or "proxy authentication" in top_joined:
        return (
            "Treat this as a proxy authentication issue. Add the required credentials to proxy_url "
            "and set no_proxy for localhost, 127.0.0.1, the Kubernetes API host, and the cluster service domain."
        )
    if "lodging" in joined or "hotel" in joined:
        return (
            "Stay at or below the city lodging limit when possible. A manager can approve up to "
            "25 percent above the limit for an official conference hotel; above that needs finance approval."
        )
    if "first class" in joined:
        return (
            "First class is not reimbursable by default. An overnight or long flight may support "
            "premium economy, but first class requires legal approval for a disability accommodation."
        )
    if "30 calendar days" in joined:
        return (
            "Submit the report within 30 calendar days after the trip. Late reports need both manager "
            "and finance approval before reimbursement."
        )
    return "Use the listed canonical statements as the authoritative answer."


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask approved AIPP source objects a question.")
    parser.add_argument("question", help="Question to answer from canonical AIPP source.")
    args = parser.parse_args()
    print(answer(args.question))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
