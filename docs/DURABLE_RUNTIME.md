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

## Approval ledger

The `ApprovalLedger` records approval requests before governed changes or future external side effects.

Current governed action type:

- `self_improvement`

Statuses:

- `pending`
- `approved`
- `rejected`

The controller still performs no external side effects. It produces plans, records proposals, and opens approval requests when a proposed change requires human approval.

## CLI example

```bash
PYTHONPATH=src python3 -m hermes_cognitive_kernel.cli \
  --demo \
  --persistence-summary \
  --db-path .runtime/kernel.sqlite \
  --log-path .runtime/kernel.jsonl
```

## Verification

```bash
make test
```

Expected current result:

```text
Ran 11 tests
OK
```
