# Protected Workflow Smoke Test

This document exists to verify the repository's protected `main` workflow.

Current expected path for normal changes:

1. Create a branch from `main`.
2. Commit a small, reviewable change.
3. Open a pull request.
4. Wait for the required GitHub Actions check named `test`.
5. Merge with a linear-history-compatible method such as squash merge.
6. Delete the feature branch after merge.

The repository should reject unsafe protected-branch behavior such as force pushes or branch deletion on `main`.
