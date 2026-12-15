# Codex Engineering Kit

> Evidence-bound engineering workflows for OpenAI Codex: native plugin packaging, focused skills and subagents, lifecycle guardrails, verification, evals, state/compaction, and release contracts.

**Status:** v1.1.0-beta.3 release candidate ([release page](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.3)). The published [v1.1.0-beta.2](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.2) remains available with its own instructions. Test a public beta at the exact source commit recorded on its release page. CEK is an independent community project.

Codex Engineering Kit (CEK) is an independent engineering toolkit for Codex. It turns planning, architecture, debugging, review, testing, security, performance work, and release readiness into explicit, inspectable contracts.

CEK is **not an official OpenAI or Anthropic project**. No endorsement is implied. Runtime claims are intentionally scoped to the exact evidence recorded in this repository.

## Try the Windows beta

Start with the [user quickstart](docs/quickstart.md), [troubleshooting](docs/troubleshooting.md),
[beta release notes](docs/release/v1.1-beta.3.md), and [external tester guide](docs/beta-tester-guide.md). The beta.3 Windows x64 setup uses the pinned Codex CLI 0.173.0 npm package,
PowerShell 7+, Python 3.11+, Node.js 22+ with npm, and Git.
Installation and the local integrity demo require no login. A model task requires
your separately authorized Codex login; CEK never transfers credentials.

One real model-driven task passed on main `e5dc249`: installed CEK skills were
read, a failing test was reproduced, one line was fixed, a distinct native reviewer
ran, and a separate process verified the final artifacts and candidate identity.
This is one small fixture, not a task-success rate or competitive benchmark.
See the [scoped workflow record](docs/research/evidence/cek-real-workflow-20261106.json).
That earlier run used package 1.0.0 on the named main commit. A separate
**18 November 2026 post-release smoke** ran one genuine model-driven task on
the published `v1.1.0-beta.1` tag (commit `e4d9430`), with independent verification:
[scoped beta smoke record](docs/research/evidence/cek-beta-smoke-20261118.md).
One tiny task does not establish general reliability, cost advantage or CEK-versus-ECC superiority.

A fresh `CODEX_HOME` still inherited 143 user-global skills and five system skills
in the observed session, in addition to CEK's eight. It is not complete skill
isolation. No account plugins or global skills were changed. Model interruption
recovery, costs and general reliability are not established by this run.

## Use CEK in Antigravity

The [Antigravity integration guide](docs/antigravity.md) shows how to build and install CEK Workflows locally. It bundles the shared verifier with commands for planning and review.

## Release evidence first

The retained v1.0 evidence separates four kinds of statements; the beta keeps those historical runtime scopes:

| State | Meaning |
| --- | --- |
| **IMPLEMENTED** | Deterministic implementation/repository evidence exists. |
| **VERIFIED** | Exact runtime evidence supports the stated wording for the named runtime scope. |
| **LIMITED** | The implementation exists, but an unresolved runtime, measurement, or compatibility boundary prevents a broader claim. |
| **PLANNED** | Outside the current implemented boundary. |

Source-of-truth release documents:

- [`docs/release/compatibility-matrix.md`](docs/release/compatibility-matrix.md) — per-surface CLI and separately tracked Desktop status;
- [`docs/release/claim-evidence-matrix.md`](docs/release/claim-evidence-matrix.md) — allowed public wording and evidence for each v1 claim;
- [`docs/release/v1.0-readiness.md`](docs/release/v1.0-readiness.md) — retained v1.0 release-gate decision and provenance, not beta approval;
- [`docs/benchmark.md`](docs/benchmark.md) — fixed benchmark protocol and reporting boundary;
- [`docs/install.md`](docs/install.md) — managed lifecycle and ownership contract;
- [`SECURITY.md`](SECURITY.md) — trust, secret, hook, and local-state boundaries.

Reviewer resources:

- [`docs/presentation/openai-project-brief.md`](docs/presentation/openai-project-brief.md) — concise evidence-bound product narrative;
- [`docs/presentation/evidence-index.md`](docs/presentation/evidence-index.md) — material claims mapped to tests, runtime records, and limitations;
- [`docs/demo/representative-workflow.md`](docs/demo/representative-workflow.md) — short reproducible RED/GREEN workflow and retained reviewer evidence path.

- [`docs/verification/product-integrity.md`](docs/verification/product-integrity.md) — candidate-bound verification, local recovery and native diagnostics with a credentials-free demo.

## Architecture and roadmap

- [`docs/architecture.md`](docs/architecture.md) — current implemented architecture vs approved v1 target;
- [`ROADMAP.md`](ROADMAP.md) — evidence-gated v1 workstreams and deferred boundaries.

## What v1.0.0 contains

| Capability | Evidence-bound status |
| --- | --- |
| Native `.codex-plugin` packaging + repo-local marketplace | Runtime-verified on Codex CLI 0.147.0 and 0.153.0; Desktop 0.152.0 remains separately tracked. |
| 8 plugin-native skills | Packaged with deterministic content contracts; direct CLI 0.153.0 skill discovery remains `NOT_RUN`. |
| Native hooks through default `hooks/hooks.json` discovery | Runtime-verified on CLI 0.153.0; historical CLI 0.147.0 SessionEnd and Desktop 0.152.0 remain separate limitations. |
| Explicit manifest `hooks` override | Runtime-verified only on CLI 0.153.0; historical CLI 0.147.0 and Desktop 0.152.0 remain blocked. |
| 8 project-local native agent definitions | `reviewer` and `explorer` have CLI 0.153.0 lifecycle evidence; the other definitions have deterministic contracts only. |
| 9 parent-context role contracts | Implemented as orchestration references; they are not autonomous agents. |
| Bounded state + compaction continuation | Runtime-verified on CLI 0.147.0 and 0.153.0; Desktop 0.152.0 remains separately tracked. |
| Verification engine + deterministic eval tooling | Implemented and exercised by repository CI/contracts. |
| Manual Git-worktree conflict-stop/cleanup acceptance | Implemented; this is not a claim about Codex-managed Desktop worktrees. |
| Backend/frontend domain pattern skills | Implemented as optional, narrow evidence packs. |
| A/B/C context benchmark | Frozen authenticated campaign completed: 34 PASS / 11 retained FAIL; no superiority or statistical-significance claim. |
| Three-OS repository CI | Deterministic contracts run on Ubuntu, Windows, and macOS; this is not blanket Codex runtime compatibility. |

## Eight active skills

```text
orchestrator
continuous-learning
eval-harness
verification-loop
software-architecture
concurrency-performance
backend-patterns
frontend-patterns
```

The domain packs are optional in routing terms: they are loaded when backend or frontend implementation/review evidence calls for them rather than being treated as universal guidance.

The canonical shipped-asset inventory is `release_contracts/assets.json`. Skill `agents/openai.yaml` files are interface metadata, not agent definitions.

Here, plugin-native identifies the packaged skill class. Direct skill discovery on Codex CLI 0.153.0 remains `NOT_RUN`; file presence and packaging are not promoted to runtime-discovery evidence.

## Native Codex plugin structure

```text
codex-engineering-kit/
├── .codex-plugin/plugin.json       # native plugin manifest
├── .agents/plugins/marketplace.json# repo-local development marketplace
├── .codex/agents/                  # project-local custom subagents
├── hooks/hooks.json                # default native hook discovery
├── hooks/scripts/                  # bounded Python hook dispatcher
├── runtime/                        # versioned bounded local-state helpers
├── skills/                         # eight shipped skills
├── workflows/                      # explicit engineering workflows
├── benchmarks/                     # fixed benchmark protocol/reporting
├── release_contracts/              # machine-readable claim/compatibility data
├── scripts/                        # installer/verification/acceptance helpers
├── tests/                          # deterministic repository contracts
└── docs/                           # architecture, evidence, release matrices
```

## Requirements

- Git;
- OpenAI Codex for runtime/plugin use;
- **Python 3.11+ for v1.0.0 hook/runtime-dependent features and repository validation**;
- PowerShell 7+ for the Windows quickstart and all seven shipped PowerShell entrypoints.

The repository's deterministic CI covers Ubuntu, Windows, and macOS contracts. That CI coverage must not be read as proof that every Codex runtime feature behaves identically on every OS.

## Managed install, verification, update, and uninstall

Clone the repository:

```text
git clone https://github.com/aydemir0/codex-engineering-kit.git
cd codex-engineering-kit
```

Managed onboarding requires Python 3.11+ and a verified Windows x64 Codex CLI layout. The 0.173.0 Code Mode preflight also requires Node.js 22 or later. Follow [the runtime setup](docs/install.md) first. Create a new empty profile and disposable project as shown in the quickstart. [Export the reviewed commit](docs/install.md#export-the-marketplace-source-on-windows) so Git metadata stays out of the Windows plugin cache. Run from the checkout and pass the export, profile, and project explicitly.

```text
python scripts/cek_lifecycle.py install --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py verify --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
```

The install command verifies the runtime layout and installs the plugin in the selected `CODEX_HOME`. It checks the cached `.codex-plugin/plugin.json`, eight plugin-native skills, and `hooks/hooks.json`. It then provisions `.codex/agents/reviewer.toml` into the project and writes ownership manifests for the plugin and reviewer. The 0.155.1 path also probes its pinned Code Mode host.

**Included in beta.2:** Managed lifecycle subprocesses have a bounded
120-second default timeout, configurable using `--codex-timeout-seconds`.
A timeout reports the precise phase, preserves existing ownership manifests
and does not blindly roll back a possibly partial native CLI operation.
See [timeout handling and recovery](docs/install.md#bounded-codex-lifecycle-operations).
The frozen `v1.1.0-beta.1` tag does **not** contain this update.

The 0.147.0/0.153.0 tables and release evidence retain their historical,
feature-specific scope. They do not establish behavior on 0.155.1. The separately recorded one-task run
establishes only its named workflow and reviewer behavior. See [current runtime boundaries](docs/verification/runtime-compatibility.md).

The reviewer is a Codex-native **project-local** agent. It is not a plugin-native custom agent. Plugin-native custom agents are unsupported/deferred on Codex CLI 0.153.0 because plugin installation does not register custom agent roles there.

Update, verify again, and uninstall with the same project and `CODEX_HOME`:

```text
python scripts/cek_lifecycle.py update --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py verify --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py uninstall --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py verify-clean --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
```

The lifecycle refuses a pre-existing reviewer, a marketplace name bound to another checkout, modified managed content, an unsupported CLI version, and incomplete ownership state. Update replaces only hash-matched CEK-owned content. Uninstall delegates plugin/cache removal to Codex, removes a marketplace only when this lifecycle added it, removes the project-local reviewer only when its ownership hash still matches, and preserves unrelated or modified user files. The managed path does not copy `auth.json`, credentials, normal-profile configuration, or user-private skills.

The native plugin cache contains packaged skills and hooks; installation does not by itself prove interactive skill discovery. Runtime hook and reviewer claims remain scoped by the [compatibility matrix](docs/release/compatibility-matrix.md).

### Existing PowerShell skill installer

The toolkit-owned skill installer remains available:

```powershell
pwsh -NoProfile -File scripts/install.ps1 -DryRun
pwsh -NoProfile -File scripts/install.ps1
```

Its ownership model uses deterministic hashes, refuses unsafe overwrite by default, and backs up forced replacements. This installer is a separate delivery path from the native plugin acceptance surface.

The PowerShell installer owns six core skills; the optional domain packs are plugin-only.

## Native hooks and trust boundary

v1.0.0 ships `hooks/hooks.json` and bounded hook handlers for lifecycle evidence, state/compaction, and narrow PreToolUse deny/allow guardrails.

The primary plugin manifest intentionally uses default `hooks/hooks.json` discovery. An explicit manifest override was verified only in a disposable CLI 0.153.0 acceptance copy; historical CLI 0.147.0 and Desktop 0.152.0 support are not claimed. See the [compatibility matrix](docs/release/compatibility-matrix.md).

Hooks are guardrails, not a sandbox or a substitute for Codex trust/review controls. Python availability is required for the shipped Python hook dispatcher. See [SECURITY.md](SECURITY.md).

## Native subagents and bounded state

Project-local agent definitions live in `.codex/agents/`. On CLI 0.153.0, distinct project-local lifecycle evidence exists for the shipped `reviewer` and `explorer`; the remaining definitions are contract-validated but not individually runtime-smoked.

Plugin installation does not register custom agent roles on Codex CLI 0.153.0. Plugin-native custom agents are unsupported/deferred at that boundary; project-local provisioning is a separate mechanism. No Desktop behavior is inferred.

`.codex-kit` runtime state is local/ignored and uses bounded schemas. Read-only agent instructions are policy guidance, not an operating-system sandbox.

## Verification and evals

CEK prefers deterministic evidence when it can be obtained: exit codes, schema checks, tests, repository contracts, and file/state invariants take priority over model confidence.

Verification tooling discovers project-native gates where supported, records attempted/uncovered test families, and returns `partial` instead of a false GREEN when detected tests are not verified. CI consumers should opt into `--require-complete` to receive exit code 2 for partial verification. See [test-family coverage and limitations](docs/verification/test-coverage.md). The eval layer separates capability and regression checks and prefers deterministic graders before model-assisted judgment.

## Manual worktree acceptance

The repository includes deterministic acceptance for manual Git-worktree creation, isolated writes, conflict-stop behavior, cleanup, and residual-worktree checks.

This is deliberately narrow: it does **not** establish Codex Desktop-managed worktree behavior.

## Context benchmark protocol

The repository defines a fixed 45-run A/B/C protocol:

- A — naive always-loaded;
- B — progressive disclosure;
- C — isolated subagent.

The frozen campaign contains 45 authenticated runs with A 15/15 PASS, B 15/15 PASS, C 4/15 PASS, and 34 PASS / 11 retained FAIL overall: 9 missing-lifecycle failures and 2 quality-contract failures. There was no retry or replacement of failed counted attempts. These descriptive measurements do not establish statistical significance, general efficiency, context reduction, latency advantage, quality superiority, or benchmark leadership. The unauthorized connector startup warning observed on CLI 0.153.0 remains documented; no connector isolation claim is inferred. See [`docs/research/evidence/codex-v1-ws6-benchmark.md`](docs/research/evidence/codex-v1-ws6-benchmark.md).

## Continuous learning

Continuous learning remains review-gated:

```text
completed work
  -> evidence extraction
  -> candidate normalization
  -> sensitive-data rejection
  -> deduplication
  -> confidence + scope
  -> pending_review
  -> human approval
```

Candidates are not automatically installed, promoted, or executed. Learned shell content is never an automatic execution source.

## MCP integrations

Secret-free metadata templates remain available for GitHub, Supabase, Vercel, Railway, and Cloudflare. Provider authentication remains local; generated templates do not contain credentials.

## Compatibility boundary

Tracked runtime baselines are:

- Codex CLI 0.147.0;
- Codex CLI 0.153.0;
- Codex Desktop bundled CLI 0.152.0.

CLI 0.153.0 has the current v1 bounded evidence. CLI 0.147.0 retains historical limitations, including SessionEnd classification and explicit-hook coverage. The Desktop 0.152.0 acceptance campaign remains blocked in the current execution harness and no CLI result is inferred as Desktop behavior.

Therefore v1.0.0 does not claim a fully verified compatibility window. Use the [compatibility matrix](docs/release/compatibility-matrix.md) for the exact surface-by-surface state.

## Development

Core deterministic checks include:

```text
python -m unittest tests.test_release_contract -v
python -m unittest tests.test_plugin_compatibility -v
python tests/validate_content.py
python -m release_contracts.cli validate --claims release_contracts/claims.json --compatibility release_contracts/compatibility.json
```

Additional Plan D/E suites cover verification, evals, worktrees, domain packs, benchmark contracts, plugin/hook behavior, installer lifecycle, learning, and MCP configuration.

## Attribution

Codex Engineering Kit is an independent implementation. Some high-level workflow and agent-organization ideas were inspired by the MIT-licensed Everything Claude Code project by Affaan Mustafa. CEK's native Codex plugin, hook, subagent, state, verification, and release-contract implementation is maintained here and does not represent Claude-specific APIs as Codex behavior.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). No endorsement by OpenAI, Anthropic, or upstream project authors is implied.

## Contributing

Changes to the plugin manifest, native hooks, state schemas, custom agents, active skill surface, verification semantics, release evidence model, or installer ownership rules are architectural changes and should include corresponding deterministic contracts and bounded evidence.

See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT License. See [`LICENSE`](LICENSE).
