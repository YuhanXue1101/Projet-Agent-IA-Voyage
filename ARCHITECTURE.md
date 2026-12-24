# Architecture

## Current offline workflow

```mermaid
flowchart TD
    UI[Streamlit or CLI] --> H[harness.run]
    H --> V[Validate request and required fields]
    V -->|missing| C[Clarification]
    V -->|complete| R[context.route]
    R --> S[registry.SKILLS]
    S --> T[Runner and tool registry]
    T --> F[offline.py]
    F --> A[Pydantic validation]
    A --> E[State.results]
    E -->|full trip| P[Planning and budget]
    P --> Z[Final state and trace]
    E -->|targeted search| Z
    C --> Z
    T -->|terminal failure| Z
    Z --> UI
    UI --> DB[(SQLite)]
```

Users select an explicit intent. Each search can run independently. Planning consumes the sorted results. A short Python sequence keeps control flow visible. A name-to-function registry lets contributors replace a single skill. Pydantic checks boundaries and SQLite provides local replay without a database server.

`context.py` checks required fields and chooses the route. The current context is a structured request. Searches filter by city, applicable dates, capacity and preferences. Planning takes the cheapest eligible flight and stay, then selects at most one unique visit per day within the remaining budget. It prioritizes interests and tries to reserve indoor options for rainy days. Free days are valid. Travel days stay free when flight times leave no room for a visit. This greedy strategy cannot guarantee an optimal itinerary. `validation.py` then recomputes costs and constraints independently before the plan is accepted.

Runner checks permissions and counts all attempts. Defaults allow six total calls and one retry per tool for TimeoutError or ConnectionError. The configurable ranges are 1–50 calls and 0–5 retries. Invalid output stops execution. Local functions have no wall-clock deadline. Future network adapters must set their own timeouts. The CLI and Streamlit save terminal states including domain failures. Inputs rejected before state creation are never stored.

## Target architecture

```mermaid
flowchart LR
    U[Text and corrections] --> G[LangGraph]
    M[(SQLite session state)] <--> G
    G --> B[Scoped context and sourced documents]
    B --> L[Ollama]
    L --> D[Structured decision]
    D --> V{Python checks}
    V -->|clarify or approve| U
    V -->|allowed| S[Registries and skills]
    S --> T[Validated and bounded tools]
    T --> F[Local catalogue or adapters]
    F --> K[Verify results and budget]
    K -->|bounded correction| G
    K -->|finish| X[Answer and trace]
```

P1 will implement session state, clarification recovery and turn limits in LangGraph. Ollama will propose an intent and fields for validation. P3 will select relevant constraints, results and sourced excerpts. P2 will enforce tool contracts across providers. P4 will verify costs and request approval before relaxing constraints. A refusal preserves the original constraints. Payments are out of scope.

Local inference limits costs. Record the model digest and parameters for both systems. Keep deterministic development runs separate from recorded inference traces for the final presentation.
