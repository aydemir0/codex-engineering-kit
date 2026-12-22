---
name: cek-plan
description: Plans nontrivial engineering changes by inspecting the affected entry points, existing contracts, and verification steps.
---

# Plan a change

1. Identify the requested outcome, normal entry points, and behavior that existing callers expect.
2. Read the affected code paths and repository instructions. Locate the current tests and any known migration or rollout constraints.
3. Choose the smallest maintainable change that meets the request. Explain alternatives only when a choice would affect the outcome.
4. List the files or components involved, the order of changes, and the observable checks that will demonstrate success. Keep ordinary implementation choices moving and surface only blockers that need the user.
