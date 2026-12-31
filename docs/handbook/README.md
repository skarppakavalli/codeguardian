# CodeGuardian Engineering Handbook

**Version:** 1.0  
**Status:** Working baseline  
**Last reviewed:** 2026-12-31

This handbook is the shared engineering reference for CodeGuardian. It records what the product is intended to do, how the system is designed, how contributors work, and which decisions have been made.

> This is a living document. Update it through pull requests whenever implementation, scope, architecture, or engineering practices change.

## How to read this handbook

- **Implemented** — present in the repository and supported by tests or direct inspection.
- **Partially implemented** — some pieces exist, but the complete capability is not finished.
- **Planned** — agreed direction, not yet implemented.
- **Undecided** — needs a deliberate decision before implementation.

The status labels describe the repository as inspected on 2026-12-31. Re-check them before relying on them after further development.

## Contents

1. [Product vision and scope](01-product-and-requirements.md)
2. [Architecture and component responsibilities](02-architecture.md)
3. [Technology decisions and ADRs](03-technology-decisions.md)
4. [Development, collaboration and testing](04-engineering-workflow.md)
5. [Privacy and security](05-privacy-and-security.md)
6. [Roadmap and acceptance criteria](06-roadmap.md)
7. [Diagrams](../architecture/README.md)

## Source of truth

- Source code and tests: this GitHub repository.
- Product and engineering decisions: this handbook and Architecture Decision Records (ADRs).
- Work status: GitHub Issues and Projects.
- Visual architecture: editable draw.io files under `docs/diagrams/`.
- Chat discussions are useful for exploration, but durable decisions must be transferred into this repository.

## Updating the handbook

1. Make the implementation or decision change in a feature branch.
2. Update the relevant handbook section and draw.io diagram in the same PR.
3. Mark status accurately; do not label planned work as implemented.
4. Add an ADR when a decision materially changes architecture, dependencies, privacy, or public interfaces.
5. Ask another contributor to review the change.

## Current baseline

The repository currently has a Python package scaffold, Pydantic models, Tree-sitter dependencies for Java and Python, ingestion/parser modules, and pytest tests. Java and Python parsing/extraction work is in progress. The complete repository graph, retrieval, local LLM workflow, user-facing onboarding/investigation features, and polished installable CLI experience are future milestones, not completed capabilities.
