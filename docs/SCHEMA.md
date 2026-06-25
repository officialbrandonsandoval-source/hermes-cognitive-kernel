# Durable Runtime SQLite Schema

The kernel uses a local SQLite database for durable runtime state.

Current schema version: **1**

Schema versioning is tracked in:

```sql
schema_migrations(version INTEGER PRIMARY KEY, name TEXT, applied_at TEXT)
```

## Tables

| Table | Purpose |
|---|---|
| `schema_migrations` | Applied schema migration versions. |
| `runs` | One row per kernel run with selected goal, status, and full JSON result. |
| `observations` | Normalized environment observations and input signals. |
| `facts` | Symbolic facts inferred from observations. |
| `goals` | Generated goals and their scoring payload. |
| `feedback` | Outcome feedback after a safe plan/execution simulation. |
| `improvement_proposals` | Governed self-improvement proposals. |
| `approval_requests` | Human/system approval ledger for governed changes and sensitive actions. |
| `events` | Structured runtime events mirrored from JSONL logging. |

## Migration rules

1. Never mutate existing rows without a migration.
2. New tables should be additive when possible.
3. New columns should be nullable or have safe defaults.
4. Every schema change increments `SQLitePersistence.SCHEMA_VERSION`.
5. Add a test proving the new migration version is recorded.
6. Keep `.runtime/` ignored; runtime databases are local artifacts, not source files.
