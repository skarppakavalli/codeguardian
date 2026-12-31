# CodeGuardian diagrams

Editable `.drawio` files in this folder are the diagram source of truth. Open them with https://app.diagrams.net/. Export PNG or SVG only as convenience previews; do not edit exported images as the source.

## Diagram set
- `system-architecture.drawio` — target end-to-end architecture.
- `batch-1-ingestion.drawio` — repository discovery and manifest flow.
- `batch-2-parsing.drawio` — parser registry and language extraction.
- `batch-3-graph.drawio` — normalized entities and relationship graph.
- `batch-4-local-llm.drawio` — retrieval, context building, and local inference.
- `batch-5-features.drawio` — onboarding and guided investigation.
- `batch-6-packaging.drawio` — quality checks and release flow.

These diagrams describe the intended design and delivery flow. They are not proof that every depicted component is implemented. Update them after each batch and keep them consistent with code and handbook status.
