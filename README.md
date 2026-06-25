# Hermes Cognitive Kernel

A modular, truth-bounded cognitive architecture scaffold.

This project implements the runnable foundation for the system described in the prompt:

- Neuro-symbolic hybrid processing
- Dynamic goal formation
- Governed recursive self-improvement proposals
- SQLite persistence for runs, observations, facts, goals, feedback, proposals, approvals, and events
- Structured JSONL runtime logs
- Durable approval ledger before external side effects
- Approval-backed policy gate for future external actions
- Truth-bounded local/cloud model adapter runtime with approval-gated remote calls
- Config-file, pyproject, CLI, and environment overrides
- Animated browser visual demos from runtime state
- Agent state transfer boundaries
- Shared agent memory and collective intelligence merging
- A main orchestration controller

## Critical truth boundary

This system does **not** transfer human consciousness.

The `ConsciousnessTransfer` and `ConsciousnessSharing` module names are preserved for compatibility with the requested architecture, but their real implementation is intentionally bounded:

- Human consciousness upload: **unsupported**
- BCI neural data ingestion: **adapter stub only; requires real hardware, consent, clinical/legal review, and scientific validation**
- Agent state transfer: **supported as JSON snapshots**
- Agent memory sharing: **supported for explicit runtime records and signed payloads**

The system is designed to avoid fake certainty. It treats consciousness-related claims as unsupported unless independently verified by real science, hardware, consent, and law.

## Quick start

```bash
cd /path/to/hermes-cognitive-kernel
PYTHONPATH=src python3.11 -m unittest discover -s tests -v
PYTHONPATH=src python3.11 -m hermes_cognitive_kernel.cli --demo
```

Or use the included Makefile:

```bash
make test
make demo
```

Or install the repo-local launcher into `~/.local/bin`:

```bash
scripts/install-hermes-cli.sh --dry-run
scripts/install-hermes-cli.sh
hermes-cli --help
```

The installer refuses to overwrite a non-symlink target unless `--force` is passed.

Run with durable runtime summary:

```bash
PYTHONPATH=src python3.11 -m hermes_cognitive_kernel.cli --demo --persistence-summary
```

Run the visual demo command the repo now supports:

```bash
PATH="$PWD/bin:$PATH" hermes-cli --persistence-summary --visual-demo --demo-mode advanced --demo-duration 60
```

The command writes a self-contained animated HTML artifact under `.runtime/visuals/`.

The CLI also accepts perception request flags:

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --persistence-summary \
  --visual-demo \
  --demo-mode advanced \
  --demo-duration 60 \
  --visual-recognition \
  --facial-recognition \
  --eye-tracking \
  --emotional-tracking
```

Those flags are truth-bounded. They record governed requests and approval entries, but they do **not** start camera, microphone, biometric, gaze, or emotion capture.

Run the dry-run model adapter boundary:

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --demo \
  --model-prompt "Explain the selected goal in one sentence." \
  --model-provider dry_run
```

Remote/cloud model adapters are approval-gated. See [`docs/MODEL_ADAPTERS.md`](docs/MODEL_ADAPTERS.md).

## Architecture

```text
HermesConsciousness / HermesCognitiveKernel
├── NeuroSymbolicCore
│   ├── NeuralPatternCore           # dependency-free pattern recognizer adapter
│   ├── SymbolicReasoningEngine     # facts, queries, lightweight inference rules
│   └── IntegrationLayer            # neural outputs -> symbolic facts
├── DynamicGoalFormation
│   ├── CuriosityModule             # novelty scoring
│   ├── HypothesisGenerator         # testable hypotheses from facts
│   └── GoalManager                 # value/risk/novelty/urgency scoring
├── ModelAdapterRuntime
│   ├── DryRunModelAdapter          # default no-network boundary
│   ├── OllamaAdapter               # local loopback model calls
│   └── OpenAICompatibleAdapter     # approval-gated HTTP model calls
├── RecursiveSelfImprovement
│   ├── MetaLearningController      # feedback -> learning adjustments
│   └── OptimizationEngine          # dry-run governed proposals, not self-modifying code
├── ConsciousnessTransfer
│   ├── BCIIntf                     # explicit unsupported boundary
│   ├── MemoryMapper                # AgentStateSnapshot -> JSON-safe dict
│   └── ConsciousnessUploader       # writes agent snapshots, not human consciousness
└── ConsciousnessSharing
    ├── SharedMemory                # explicit shared runtime records
    ├── CollectiveIntelligenceEngine# merge facts/goals from agents
    └── CommunicationProtocol       # HMAC-signed payload envelopes
```

## Example

```python
from hermes_cognitive_kernel import HermesConsciousness

kernel = HermesConsciousness()
result = kernel.run_once({
    "source": "demo",
    "message": "new error spike in worker logs",
    "error_count": 7,
})

print(result["selected_goal"].name)
```

## Development standard

This is not a claim of AGI, sentience, or consciousness transfer. It is a production-oriented scaffold for orchestrated cognition-like workflows with explicit limits, testable components, and safe upgrade paths.
