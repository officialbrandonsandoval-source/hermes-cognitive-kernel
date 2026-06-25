# Architecture Notes

## Design objective

Build the requested massive-system foundation without pretending unsupported science is real.

The implementation is modular so heavier components can replace the default adapters:

- `NeuralPatternCore` can be replaced by PyTorch, TensorFlow, ONNX, llama.cpp, or an API model.
- `SymbolicReasoningEngine` can be replaced by RDFLib, OWL, Prolog, Datalog, or a graph database.
- `SQLitePersistence` can be replaced or supplemented by Postgres, Supabase, Redis, NATS, or a vector store.
- `StructuredLogger` writes JSONL events and mirrors events into SQLite.
- `ApprovalLedger` and `PolicyGate` form the checkpoint before governed changes or future external side effects.
- `ModelRuntime` provides the v0.2 model adapter boundary: `dry_run`, local `ollama`, and approval-gated `openai_compatible` HTTP calls.
- `KernelConfig` loads from pyproject, config files, CLI flags, and environment variables.
- `PerceptionRuntime` accepts visual/facial/eye/emotional tracking requests only as governed, non-capturing capability reviews.
- `VisualDemoRenderer` writes self-contained animated HTML demos from runtime state.
- `OptimizationEngine` can be connected to a human-approved deployment/change-management pipeline.

## Capability classification

| Capability | Status | Reason |
|---|---|---|
| Neuro-symbolic pattern-to-fact flow | Verified in tests | Runs locally with deterministic outputs. |
| Dynamic goal selection | Verified in tests | Error spikes select triage goal. |
| Model adapter runtime | Verified in tests | Dry-run boundary, approval-gated OpenAI-compatible HTTP execution, prompt-hash approval matching. |
| Recursive self-improvement | Bounded prototype | Produces dry-run proposals only. |
| Agent state transfer | Verified in tests | Writes JSON snapshots with explicit boundary labels. |
| Consciousness transfer | Unsupported | No valid implementation exists here. |
| Consciousness sharing | Reframed | Implemented as explicit agent runtime-state merge only. |

## Upgrade path

1. Connect `ModelRuntime` to approved local/cloud model providers for specific kernel tasks.
2. Replace `NeuralPatternCore.predict()` internals with a real model adapter where useful.
3. Add persistence to `SymbolicReasoningEngine`.
4. Add transport-backed shared memory with access control.
5. Add observability: structured logs, metrics, traces, and audit trails.
6. Add policy gates before any real-world actuator or external API write.
