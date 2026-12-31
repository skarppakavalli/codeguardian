# ADR-003: Local-only LLM inference for the MVP

- **Status:** Accepted (privacy constraint); runtime/model selection undecided
- **Decision:** MVP source code and prompts must not be sent to hosted model APIs. Inference must run locally or on explicitly controlled private infrastructure.
- **Context:** CodeGuardian is intended to analyze proprietary repositories.
- **Consequences:** Evaluate local runtimes and open-weight models against contributor hardware, quality, latency, context length, and license terms. Ollama is a candidate, not a finalized dependency.
