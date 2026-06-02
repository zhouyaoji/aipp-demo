# AIPP Demo: Canonical AI Source to Human DITA Docs and Support Agents

This repository is a small, local-first demonstration of the AI Publication Protocol
(AIPP) idea:

> Publish authoritative knowledge once in machine-native canonical form, then derive
> human renderings from it as needed.

The demo includes two canonical source objects:

- `aipp/objects/telemetry-collector.json`: a product knowledge source for a
  fictional observability collector.
- `aipp/objects/travel-expense-policy.json`: a smaller policy example retained
  as a second object.

The product knowledge source is intentionally richer than generated human
documentation. It includes customer support cases, use cases, troubleshooting,
specific environment guidance, conceptual explanations, detailed instructions,
reference facts, citations, entities, relationships, lifecycle state, and
rendering references.

Human-facing DITA output is generated from selected sections of that source,
while the sample AI agent reads approved canonical source objects directly before
rendering. This shows the pitch: humans get smaller, clearer docs for learning
the product and performing common tasks, while AI gets comprehensive,
authoritative, parseable material for troubleshooting, configuration, and edge
cases that would be too expensive or too noisy to publish as ordinary docs.

## Repository Layout

```text
aipp/
  discovery.json                     # Example /.well-known/aipp document
  feed.json                          # Append-only lifecycle feed example
  state/
    telemetry-collector.state.json   # Current lifecycle state
    travel-expense-policy.state.json # Current lifecycle state
  objects/
    telemetry-collector.json         # Canonical product support knowledge
    travel-expense-policy.json       # Canonical AIPP object version
scripts/
  generate_dita.py                   # Produces human-oriented DITA from AIPP
  ask_agent.py                       # Answers questions from approved canonical source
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
python3 scripts/ask_agent.py "My Kubernetes spans disappear and the memory limiter logs keep appearing"
python3 scripts/ask_agent.py "How do I configure the collector behind a proxy that returns HTTP 407?"
python3 scripts/ask_agent.py "How do I install this in an air-gapped private registry?"
python3 scripts/ask_agent.py "Can I use first class for an overnight flight?"
```

## What This Demonstrates

The generated DITA topics in `generated/dita/` are concise and human-oriented:
they cover product overview, basic installation, and common configuration.

The canonical product source contains much more:

- Customer support case patterns.
- Troubleshooting symptoms and likely causes.
- Environment-specific deployment details for Kubernetes, OpenShift, EKS,
  proxies, TLS inspection, RHEL 8, and air-gapped registries.
- Detailed reference values and thresholds.
- Relationships from support cases to fixes.
- Citations to internal runbooks, support cases, public docs, and references.

The agent reads approved canonical source objects directly and can use:

- Normative versus explanatory statement classification.
- Applicability conditions.
- Citations and review metadata.
- Lifecycle state, so revoked or superseded content is not treated as current.
- Support and troubleshooting statements that may be too detailed for public docs.

That difference is the core AIPP argument: human docs can be clearer because they
do not have to be exhaustive, while AI assistance can become more precise because
it consumes the canonical source of customer-support-grade knowledge.

## Demo Notes

This is not a complete AIPP implementation. It is a working example meant to make
the publication pattern visible:

1. Author canonical machine-native content.
2. Validate lifecycle and required structure.
3. Generate human documentation from selected statements.
4. Let AI retrieval use the canonical source before any human rendering.
