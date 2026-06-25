# Contributing

This project uses a protected `main` branch.

Use the protected workflow documented in [`docs/PROTECTED_WORKFLOW.md`](docs/PROTECTED_WORKFLOW.md) for all normal changes.

## Standard change flow

1. Start from an up-to-date `main` branch.
2. Create a focused feature branch.
3. Keep commits small and reviewable.
4. Run the local test suite before pushing:

   ```bash
   make test
   ```

5. Open a pull request into `main`.
6. Wait for the required GitHub Actions check named `test` to pass.
7. Merge with a linear-history-compatible method, preferably squash merge.
8. Delete the feature branch after merge.

## Truth and safety boundaries

The kernel is truth-bounded. Do not add claims or features that imply:

- human consciousness transfer
- biometric capture without explicit approval and adapter support
- emotion inference as verified truth
- external side effects without approval-ledger enforcement

When in doubt, implement the smallest verifiable behavior and document the boundary clearly.
