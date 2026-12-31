# ADR-001: Python package and modular architecture

- **Status:** Accepted
- **Decision:** Build CodeGuardian as a modular Python package, with clear boundaries for ingestion, parsing, models, relationships, retrieval, LLM integration, and user-facing features.
- **Context:** The project needs to be installable, testable, extensible, and usable by more than one contributor.
- **Consequences:** Keep modules cohesive and interfaces explicit. Avoid premature service decomposition; a local package is sufficient for the MVP.
