# Roadmap

## Phase 1 — Runnable kernel foundation

- [x] Modular package structure
- [x] Neuro-symbolic adapter
- [x] Symbolic facts and inference
- [x] Dynamic goal generation and selection
- [x] Governed self-improvement proposals
- [x] Agent-state snapshot transfer
- [x] Shared agent-memory merge
- [x] CLI demo
- [x] Unit tests

## Phase 2 — Durable runtime

- [x] SQLite persistence for facts, observations, goals, feedback, runs, events, and proposals
- [x] Structured JSONL logging
- [x] Approval ledger for governed self-improvement proposals
- [x] Explicit external-side-effect boundary before any real-world action wiring
- [x] Approval-backed policy gate that blocks execution until approval
- [x] Config file, pyproject, CLI, and environment override support
- [x] Animated visual demo mode from runtime state
- [x] Truth-bounded perception request flags for visual/facial/eye/emotional tracking
- [x] SQLite schema migration tracking
- [x] GitHub Actions CI workflow
- [x] Global launcher install script

## Phase 3 — Real model adapters

- [x] Truth-bounded model adapter runtime boundary
- [x] Dry-run adapter with no network call
- [x] Local Ollama adapter boundary for loopback endpoints
- [x] Approval-gated OpenAI-compatible HTTP adapter
- [x] Prompt-hash approval matching so approved calls cannot be swapped silently
- [ ] Embedding model adapter
- [ ] Optional PyTorch/ONNX classifier adapter
- [ ] Symbolic ontology backend

## Phase 4 — Distributed agents

- [ ] Signed message bus
- [ ] Agent registry
- [ ] Shared memory authorization
- [ ] Conflict resolution
- [ ] Audit replay

## Phase 5 — Production hardening

- [ ] Threat model
- [ ] Security tests
- [ ] CI
- [ ] Load tests
- [ ] Deployment scripts
