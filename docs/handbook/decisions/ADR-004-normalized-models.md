# ADR-004: Shared normalized code models

- **Status:** Accepted direction; model contract evolving
- **Decision:** Language-specific extractors should emit shared normalized entities and relationships wherever concepts are equivalent.
- **Context:** Supporting multiple languages should not require duplicating the entire downstream graph and retrieval stack.
- **Consequences:** Keep syntax-specific details in optional metadata or language-specific adapter structures. Preserve source spans and provenance. Extend shared models deliberately rather than forcing false equivalence between languages.
