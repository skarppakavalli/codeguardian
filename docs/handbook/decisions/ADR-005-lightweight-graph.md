# ADR-005: Start with a lightweight repository graph

- **Status:** Proposed
- **Decision:** Start with an in-process graph abstraction; NetworkX is the leading candidate. Revisit persistent graph infrastructure only when demonstrated requirements justify it.
- **Context:** The MVP needs entity and relationship traversal, but does not yet require a graph database service.
- **Consequences:** Define a small graph interface so storage can change later. Neo4j and other infrastructure are out of MVP scope unless concrete scale or query requirements emerge.
