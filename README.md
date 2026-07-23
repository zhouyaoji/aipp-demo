# AIPP Demo: Canonical AI Source to Human Docs and Support Agents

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

Human-facing DITA, Markdown, and reStructuredText output is generated from selected sections of that source,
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
  generate_text.py                   # Produces Markdown and reStructuredText
  collect_sources.py                 # Builds review proposals from authoring sources
  merge_proposal.py                  # Merges an approved proposal into a new draft
  ask_agent.py                       # Answers questions from approved canonical source
  validate_aipp.py                   # Lightweight demo validation
generated/
  dita/                              # Generated DITA topics and map
  markdown/                          # Generated Markdown documents
  restructuredtext/                  # Generated reStructuredText documents
proposals/                            # Timestamped, reviewable collection results
collection.example.json              # Example source collection configuration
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

Generate Markdown and reStructuredText into separate directories:

```bash
python3 scripts/generate_text.py
# Or select one: --format markdown / --format restructuredtext
```

## Collecting Source Material

Copy `collection.example.json`, list the inputs to collect, and run:

```bash
python3 scripts/collect_sources.py my-collection.json
```

The checked-in example is runnable as-is with
`python3 scripts/collect_sources.py collection.example.json`. Add entries like
the following for other source systems:

```json
{"name": "Support handoff", "type": "file", "path": "incoming/handoff.docx"}
{"name": "Confluence page", "type": "confluence", "url": "https://example.atlassian.net/wiki/rest/api/content/123456", "token_env": "AIPP_CONFLUENCE_TOKEN"}
```

File inputs may be Markdown, reStructuredText, text, HTML, or DOCX. A Confluence
input uses a content REST API URL and may name an environment variable containing
a bearer token. Collection writes a timestamped directory under `proposals/`:

- `evidence.json` preserves extracted paragraphs, origins, timestamps, and hashes.
- `candidate.delta.json` contains proposed sections, statements, and citations.
- `REVIEW.md` explains the human review gate.

The collector never modifies `aipp/objects`. By default it makes a conservative,
mechanical proposal. An AI or other rewriting program can be inserted with
`--rewriter-command`; it must accept the candidate JSON on standard input and
return an `aipp-content-delta-v1` JSON object on standard output. Keeping this as
an external command avoids binding the repository to one model or provider and
makes the exact candidate easy to inspect in a pull request.

After a writer reviews and edits the delta, merge it into a **new** draft file:

```bash
python3 scripts/merge_proposal.py \
  aipp/objects/telemetry-collector.json \
  proposals/20260722T120000Z/candidate.delta.json \
  proposed/telemetry-collector-next.json \
  --version 2026-07-22T12:00:00Z
```

The merge checks the target object and identifier collisions, marks the new
object as an unsigned draft, and refuses to overwrite its output. A normal code
review can then compare the base object, evidence, delta, and merged draft before
the repository owner promotes and approves a new canonical source version.

Ask the source-aware AI agent a question:

```bash
python3 scripts/ask_agent.py "My Kubernetes spans disappear and the memory limiter logs keep appearing"
python3 scripts/ask_agent.py "How do I configure the collector behind a proxy that returns HTTP 407?"
python3 scripts/ask_agent.py "How do I install this in an air-gapped private registry?"
python3 scripts/ask_agent.py "Can I use first class for an overnight flight?"
```

## What This Demonstrates

The generated documents under `generated/` are concise and human-oriented:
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
