---
name: cek-verify
description: Runs the shared CEK verifier on a trusted project and reports which checks ran against the current candidate.
---

# Verify the current candidate

Read the workspace instructions and confirm which project is in scope before running commands. The verifier discovers and runs the repository's own build, lint, typecheck, and test commands when configured. Use it only in the requested, trusted project under normal terminal permissions.

Resolve `scripts/verify.py` relative to this `SKILL.md` in the loaded skill directory. Use its absolute path and the project's absolute path in the terminal so that the verified project and installed plugin are distinct:

```powershell
python -B '<skill-directory>/scripts/verify.py' --project '<project-root>' --json --require-complete
```

For independent subprojects, repeat `--include-project <relative-directory>`. Keep permission restrictions in force and surface any blocked command.

Report the actual status, test families that ran, skipped or unavailable checks, and the candidate digest when available. A complete run returns exit 0; failed checks return 1; incomplete coverage or invalid scope can return 2. Inspect the JSON result and diagnostics to identify the reason. If the code changes after verification, run it again before reporting a result for the new candidate.
