---
name: cek-review
description: Reviews a code change for correctness, regressions, and gaps in reported test evidence.
---

# Review a change

Identify the requested review scope and the changed files. Inspect the relevant diff using the workspace's normal read permissions. Pass the affected file paths, a concise diff summary, and the verification results to the bundled `cek-reviewer` subagent when it is available.

Keep the review independent of the implementation changes. Report confirmed findings in severity order with file locations and summarize untested areas. Record a reviewer result only when a distinct reviewer actually returned one.
