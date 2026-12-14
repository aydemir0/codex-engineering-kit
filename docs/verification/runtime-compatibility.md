# Current native runtime compatibility

The Windows x64 managed plugin and project-local reviewer lifecycle supports
the verified Codex CLI **0.173.0 npm layout** and the complete **0.155.1**
package. Both layouts have version-specific Code Mode host preflights.
`release_contracts/compatibility.json:currentProductRuntime` records the
0.155.1 archive, CLI and host digests alongside the historical model-driven
acceptance result. See [install.md](../install.md) for the executable paths.

## 0.173.0 managed lifecycle

The 0.173.0 CLI, Code Mode host, command runner and sandbox helper match the
individual [OpenAI release asset digests](https://api.github.com/repos/openai/codex/releases/tags/rust-v0.173.0).
CEK also checks the npm layout manifest and the previously reviewed `rg.exe`.
The no-login acceptance campaign passed clean install, verification, update,
uninstall, reinstall, reviewer conflict handling and preservation of
project-owned files. It ran from PowerShell 7.7.0 on Windows x64.
The same version exposed all eight shipped CEK skills via a local prompt-input
preview. Reviewer provisioning and skill discovery did not require a model call.

The packaged CEK probe for the 0.173.0 host uses gRPC over stdio with Node.js
22 or later. It checks the exact runtime layout, opens a bounded session,
evaluates JavaScript, verifies one fixed tool callback and its canary, and
requires the host to exit cleanly. The native runner selects the 0.173.0
Code Mode flag after that probe passes. Windows CI installs the exact Windows
x64 npm package and runs this same probe without an account or model call.

### Authenticated Windows task smoke

On December 12, 2026, a local PowerShell run on Windows x64 completed one
authenticated Code Mode task with Codex CLI 0.173.0 and CEK source commit
`4c58b39098fc956f062674d7683ac90f7725aaff`. The model used Code Mode's shell
delegate and fixed a divide-by-zero bug in a disposable Git worktree. An
independent run passed both tests, covering the expected `ValueError` and
normal division. The worktree diff contained only `src/calculator.py`, and
the original fixture repository stayed clean. Model-driven reviewer behavior
and other tasks are outside the scope of this smoke result.

## 0.155.1 runtime history

The previous public installer accepted only CLI 0.153.0. The actual official npm
installation reported that version, had its host at the supported adjacent
location, and passed plugin installation. Its CLI digest was
`0f8ed9678bca539aa6517adb0c8d50ad9a94ff5df4d21e149ae700d219fff69d`.
The native guard rejected that digest as `CODE_MODE_RUNTIME_UNSUPPORTED`.
This was an incompatible installation requirement, not proof that the host was
missing. Neither a new unverified digest nor a guard exclusion was added.

The selected complete 0.155.1 release uses the existing approved CLI/host pair:

| Artifact | SHA-256 |
| --- | --- |
| Complete Windows x64 `.tar.gz` | `f45c273b7835c192aaa9cef5b93aa9528966ac7301444632de80a565a9bf14e8` |
| CLI | `eba0f32c976667cb9298efafd98513e823eeda7b576a03ec658bb8be8d336316` |
| Code Mode host | `480da4a9a98b5b54d6656d731fbcc00c73fd4d0fc4b9aaceafc9fbdf08a7d523` |

Publisher provenance: [OpenAI release rust-v0.155.1](https://github.com/openai/codex/releases/tag/rust-v0.155.1).
Use the complete `codex-package-x86_64-pc-windows-msvc.tar.gz`, not the similarly
named single-executable archive. No global runtime or credentials need be changed.

The [v1.1.0-beta.3](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.3) release candidate uses the 0.173.0 npm layout for its [Windows quickstart](../quickstart.md). Earlier model results retain their recorded source commits.

## Enforcement and evidence boundaries

The 0.155.1 lifecycle path requires the native preflight and all six official
package files before installation mutations. Their digests come from the
independently verified release archive. The guard rejects unsafe paths,
hardlinks, unknown CLI digests,
version disagreements and missing/modified hosts. Only a digest-approved CLI
is queried for its version, using a temporary unauthenticated home and a minimal
environment. The existing host handshake, bounded JavaScript/tool delegate,
exact artifact verification and post-probe host hash checks remain in force.

Installation verifies packaged files and provisions the project-local reviewer.
CLI prompt-input enumeration can show the eight required skills without a model
call. The host probe proves JavaScript and one bounded diagnostic delegate are
callable; it does not test the model's real shell tool or task reasoning.

A separately authenticated run on source commit
`e5dc24941f9f3b858f1534d8404598579c5d8564` and package 1.0.0 completed **one**
representative bug fix using `gpt-6-astra`: installed skill reads, native shell,
RED/GREEN, a distinct native reviewer and independent candidate/artifact checks.
See the [sanitized record](../research/evidence/cek-real-workflow-20261106.json).
The published [v1.1.0-beta.1](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.1) pre-release updates packaging, onboarding
and install-path preflight. One later operator smoke ran on that exact beta.1 tag; see [its scoped record](../research/evidence/cek-beta-smoke-20261118.md). The [v1.1.0-beta.2](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.2) release track includes the later hardening; beta.1 model evidence does not transfer to beta.2.

Authenticated hook/compaction acceptance, model interruption recovery, other
agent roles, other tasks and other OS/architecture native runtimes remain
**NOT_RUN** on this configuration. Global skill inheritance remains observable;
a separate CODEX_HOME is not complete context isolation.
Historical 0.147.0/0.153.0 and Desktop 0.152.0 compatibility rows and evidence are
retained unchanged. No historical result is promoted to the new configuration.
