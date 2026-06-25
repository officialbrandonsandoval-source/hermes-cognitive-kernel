# Durable Runtime

Phase 2 adds a local durable runtime layer before any real-world actions are connected.

## SQLite persistence

Default database:

```text
.runtime/kernel.sqlite
```

Tables:

- `runs`
- `observations`
- `facts`
- `goals`
- `feedback`
- `improvement_proposals`
- `approval_requests`
- `events`

The database is local and ignored by git.

## Structured logs

Default JSONL log:

```text
.runtime/kernel.jsonl
```

Every emitted event contains:

- `event_id`
- `event_type`
- `level`
- `timestamp`
- `payload`

Events are written to JSONL and mirrored into SQLite when the kernel owns a persistence store.

## Configuration

Config can be loaded from:

1. `pyproject.toml` under `[tool.hermes-cognitive-kernel]`
2. An explicit `--config` file: `.yaml`, `.json`, or `.toml`
3. CLI overrides such as `--db-path`, `--log-path`, `--demo-mode`, and `--demo-duration`
4. Environment overrides such as `HCK_DB_PATH`, `HCK_LOG_PATH`, `HCK_DEMO_MODE`, and `HCK_DEMO_DURATION`

See `kernel.example.yaml` for the documented YAML shape.

## Policy gate

`PolicyGate` refuses external action execution unless the corresponding `ApprovalLedger` request is approved.

Flow:

1. `kernel.request_external_action(...)`
2. approval request is stored as `pending`
3. `kernel.execute_external_action(...)` returns `blocked`
4. human/system approves through `kernel.approval_ledger.approve(...)`
5. execution is allowed through the provided executor function

## Approval ledger

The `ApprovalLedger` records approval requests before governed changes or future external side effects.

Current governed action type:

- `self_improvement`

Statuses:

- `pending`
- `approved`
- `rejected`

The controller still performs no external side effects. It produces plans, records proposals, and opens approval requests when a proposed change requires human approval.

## Schema migrations

The SQLite store now records applied schema versions in `schema_migrations`.

Useful checks:

```python
from hermes_cognitive_kernel.persistence import SQLitePersistence
store = SQLitePersistence('.runtime/kernel.sqlite')
print(store.schema_version())
print(store.migration_versions())
```

See `docs/SCHEMA.md` for table documentation and migration rules.

## CLI example

```bash
PYTHONPATH=src python3.11 -m hermes_cognitive_kernel.cli \
  --demo \
  --persistence-summary \
  --visual-demo \
  --demo-mode advanced \
  --demo-duration 60 \
  --db-path .runtime/kernel.sqlite \
  --log-path .runtime/kernel.jsonl
```

## Verification

```bash
make test
```

Expected current result:

```text
Ran 18 tests
OK
```
