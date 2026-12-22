# Components and data ownership

```mermaid
flowchart TB
    A[Studio or SDK] --> B[Loopback HTTP 8891]
    C[Optional LINE and IM] --> D[Webhook 8787]
    B --> E[Owner and draft confirmation]
    D --> E
    E --> F[Plan and memory snapshot]
    F --> G[SQLite queue]
    G --> H[Single worker]
    H --> I[Scripted demo]
    H --> J[CLI, chat or local plugin]
    H --> K[Optional Room 8790]
    H --> L[Transcript and evidence checks]
    L --> M[SQLite and local Vault]
    L --> N[Optional LINE outbox]
```

One Python process owns the service lock. SQLite holds the durable job state. A single worker uses call intent and per-step input fingerprints to identify uncertain executions. Replies can be cached before the recorded state is committed. Do not infer exactly-once execution by outside vendors. The confirmation card records the active service mode. A mode mismatch blocks execution.

- main.py and runtime.py own startup and data root. One primary project per data root. This is not multi-tenant isolation.
- studio.py and public_api.py expose the Studio and the versioned local API. line046.py and channels.py are optional transports. Legacy column names and line46 workflow labels remain compatible with Schema 5.
- engine.py and council.py manage confirmation, execution, progress, publication and trace. teams.py validates structure and proposes a keyword-based order. roster.py owns profile data.
- kairos046.py owns transaction logic, revisions and CLI integration. knowledge.py handles project-scoped retrieval. extension.py implements plugins, skill text, local indexing and quote checks. A review can still approve a false statement.
- vault.py backs up the database and profiles while idle. Scheduled checks every 120 seconds, hourly target, last 48 automatic snapshots. Device sleep and workload can delay snapshots. Manual copies are separate.

This distribution does not bundle commercial models, remote search, a universal process sandbox, multi-node synchronization, an external evidence oracle or an automatic code-writing agent.
