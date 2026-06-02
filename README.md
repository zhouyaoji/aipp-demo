# AIPP Demo: Canonical AI Source to Human DITA Docs

This repository is a small, local-first demonstration of the AI Publication Protocol
(AIPP) idea:

> Publish authoritative knowledge once in machine-native canonical form, then derive
> human renderings from it as needed.

The demo uses a travel expense policy as the sample content. The canonical AIPP
object in `aipp/objects/travel-expense-policy.json` is intentionally richer than
the generated human documentation. It includes atomic statements, applicability
conditions, citations, entities, relationships, lifecycle state, edge cases, and
rendering references.

Human-facing DITA output is generated from that source, while the sample AI agent
reads the source directly before rendering. This shows the pitch: humans get
smaller, clearer docs, and AI gets comprehensive, authoritative, parseable source
material.

## Repository Layout

```text
aipp/
  discovery.json                     # Example /.well-known/aipp document
  feed.json                          # Append-only lifecycle feed example
  state/
    travel-expense-policy.state.json # Current lifecycle state
  objects/
    travel-expense-policy.json       # Canonical AIPP object version
scripts/
  generate_dita.py                   # Produces human-oriented DITA from AIPP
  ask_agent.py                       # Answers questions from canonical AIPP source
  validate_aipp.py                   # Lightweight demo validation
generated/
  dita/                              # Generated DITA topics and map
```

## Quick Start

Run the validator:

```bash
python3 scripts/validate_aipp.py
```

Generate the human DITA docs:

```bash
python3 scripts/generate_dita.py
```

Ask the source-aware AI agent a question:

```bash
python3 scripts/ask_agent.py "Can I use first class for an overnight flight?"
python3 scripts/ask_agent.py "What if my hotel is over the normal limit because of a conference?"
python3 scripts/ask_agent.py "How long do I have to submit expenses?"
```

## What This Demonstrates

The generated DITA topics in `generated/dita/` are concise and human-oriented.
They omit some machine-oriented structure, relationships, and edge-case metadata.

The agent reads `aipp/objects/travel-expense-policy.json` directly and can use:

- Normative versus explanatory statement classification.
- Applicability conditions.
- Citations and review metadata.
- Lifecycle state, so revoked or superseded content is not treated as current.
- Edge-case statements that may be too detailed for the human quick-start docs.

That difference is the core AIPP argument: human docs can be clearer because they
do not have to be exhaustive, while AI assistance can become more precise because
it consumes the canonical source.

## Demo Notes

This is not a complete AIPP implementation. It is a working example meant to make
the publication pattern visible:

1. Author canonical machine-native content.
2. Validate lifecycle and required structure.
3. Generate human documentation from selected statements.
4. Let AI retrieval use the canonical source before any human rendering.

