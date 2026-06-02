#!/usr/bin/env python3
"""Tiny source-aware policy agent for the AIPP demo.

The point is not to mimic an LLM. The point is to show the retrieval contract:
the agent reads approved canonical AIPP source, not generated human docs.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OBJECT_PATH = ROOT / "aipp" / "objects" / "travel-expense-policy.json"
STATE_PATH = ROOT / "aipp" / "state" / "travel-expense-policy.state.json"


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
    "expense": ["expense", "expenses", "expense reports"],
    "foreign": ["foreign", "currency", "non_usd"],
    "cancel": ["cancel", "cancels", "cancellation"],
}


@dataclass
class Match:
    score: int
    statement: dict


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9_]+", text.lower())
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


def score_statement(question_terms: set[str], statement: dict) -> int:
    searchable = " ".join(
        [
            statement.get("text", ""),
            statement.get("kind", ""),
            flatten(statement.get("applies_when", {})),
            flatten(statement.get("exception", {})),
        ]
    )
    statement_terms = tokens(searchable)
    overlap = len(question_terms & statement_terms)
    if overlap == 0:
        return 0

    score = overlap * 3

    if statement.get("kind") == "normative":
        score += 2
    if "MUST NOT" in statement.get("text", ""):
        score += 1
    if statement.get("exception"):
        score += 1
    return score


def answer(question: str) -> str:
    obj = load_json(OBJECT_PATH)
    state = load_json(STATE_PATH)
    if state.get("current_state") != "approved":
        return (
            f"The canonical object is currently {state.get('current_state')}; "
            "this demo agent will not treat it as authoritative."
        )

    citations_by_id = {
        citation["citation_id"]: citation for citation in obj["content"]["citations"]
    }
    question_terms = expanded_query_terms(question)
    matches = [
        Match(score_statement(question_terms, statement), statement)
        for statement in obj["content"]["statements"]
    ]
    best = [match for match in sorted(matches, key=lambda item: item.score, reverse=True) if match.score > 0]
    best = best[:4]

    if not best:
        return "I could not find a matching approved statement in the canonical AIPP source."

    lines = [
        f"Answering from canonical AIPP object: {obj['object_id']}@{obj['version']}",
        f"Lifecycle state: {state['current_state']}",
        "",
        "Most relevant approved source statements:",
    ]

    for match in best:
        statement = match.statement
        label = statement["kind"].upper()
        lines.append(f"- [{label}] {statement['text']} ({statement['statement_id']})")
        if statement.get("applies_when"):
            lines.append(f"  Applies when: {json.dumps(statement['applies_when'], sort_keys=True)}")
        if statement.get("exception"):
            lines.append(f"  Exception: {statement['exception']['allowed_when']}")
        if statement.get("citations"):
            citation_titles = [
                citations_by_id[citation_id]["title"]
                for citation_id in statement["citations"]
                if citation_id in citations_by_id
            ]
            lines.append(f"  Citations: {', '.join(citation_titles)}")

    lines.extend(
        [
            "",
            "Plain-language result:",
            synthesize_plain_language(best),
        ]
    )
    return "\n".join(lines)


def synthesize_plain_language(matches: list[Match]) -> str:
    texts = [match.statement["text"] for match in matches]
    joined = " ".join(texts).lower()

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
    if "75 usd" in joined or "receipts" in joined:
        return "Attach an itemized receipt for any single expense of 75 USD or more."
    return "Use the listed canonical statements as the authoritative answer."


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask the AIPP canonical source a policy question.")
    parser.add_argument("question", help="Question to answer from the canonical AIPP source.")
    args = parser.parse_args()
    print(answer(args.question))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
