# CEK managed lifecycle

CEK requires Python 3.11+ on Windows x64. It supports Codex CLI 0.173.0 for managed plugin and reviewer operations. The 0.173.0 Code Mode preflight uses Node.js 22 or later. The complete official 0.155.1 package uses the existing Python host probe. Older 0.153.0 lifecycle observations remain historical evidence.

## Pinned public runtime setup (PowerShell)

Requires Windows x64, PowerShell 7+, Python 3.11+, Git and the Windows `tar` utility. Use a new,
user-owned runtime directory. The complete package includes `bin/codex.exe`,
`codex-package.json`, the Code Mode host, command runner, sandbox setup and `rg`.
Do not substitute the single-executable archive or an npm launcher for this
configuration. Do not replace a normal installation or copy an existing profile.
Keep runtime, task and profile directories outside the CEK source checkout.

```powershell
$CekRuntime = Join-Path $env:LOCALAPPDATA 'CEK-Diagnostic/runtime-0.155.1'
$CekArchive = "$CekRuntime.tar.gz"
if ((Test-Path -LiteralPath $CekRuntime) -or (Test-Path -LiteralPath $CekArchive)) { throw 'Choose new runtime and archive paths; preserve existing files.' }
New-Item -ItemType Directory -Path (Split-Path -Parent $CekRuntime) -Force | Out-Null
Invoke-WebRequest -Uri 'https://github.com/openai/codex/releases/download/rust-v0.155.1/codex-package-x86_64-pc-windows-msvc.tar.gz' -OutFile $CekArchive
if ((Get-FileHash -LiteralPath $CekArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'f45c273b7835c192aaa9cef5b93aa9528966ac7301444632de80a565a9bf14e8') { throw 'Official package digest mismatch' }
New-Item -ItemType Directory -Path $CekRuntime | Out-Null
tar -xzf $CekArchive -C $CekRuntime
if ($LASTEXITCODE -ne 0) { throw 'Complete runtime extraction failed' }
$CekCodex = Join-Path $CekRuntime 'bin/codex.exe'
& $CekCodex --version
if ($LASTEXITCODE -ne 0) { throw 'CLI could not start' }
python -B -m scripts.acceptance.native_host_probe --codex $CekCodex
if ($LASTEXITCODE -ne 0) { throw 'Native runtime identity/capability check failed' }
```

Expected banner: `codex-cli 0.155.1`. The CLI digest is
`eba0f32c976667cb9298efafd98513e823eeda7b576a03ec658bb8be8d336316`;
the host digest is `480da4a9a98b5b54d6656d731fbcc00c73fd4d0fc4b9aaceafc9fbdf08a7d523`.
The checks are enforced by CEK, not accepted from runtime configuration.
The probe executes JavaScript, invokes one bounded diagnostic delegate and
verifies exact canary bytes. It performs no login, model call or Codex shell task.

## Managed installation

### Export the marketplace source on Windows

From the reviewed CEK checkout, export the commit you intend to install.
Codex copies the local marketplace source into its cache. A Git checkout
can put read-only Git object files into that cache and prevent Codex from
removing the plugin on Windows. The export contains only tracked files and
keeps Git metadata, ignored files and local profiles out of the cache.

~~~powershell
$CekCommit = git rev-parse --verify HEAD
if ($LASTEXITCODE -ne 0) { throw 'Unable to resolve the reviewed source commit' }
$CekExportRoot = Join-Path $env:LOCALAPPDATA ('CEK-Diagnostic/source-' + [guid]::NewGuid().ToString('N'))
$CekSource = Join-Path $CekExportRoot 'source'
$CekSourceArchive = Join-Path $CekExportRoot 'source.tar'
New-Item -ItemType Directory -Path $CekSource -Force | Out-Null
git archive --format=tar --output=$CekSourceArchive $CekCommit
if ($LASTEXITCODE -ne 0) { throw 'Unable to export the reviewed source' }
tar -xf $CekSourceArchive -C $CekSource
if ($LASTEXITCODE -ne 0) { throw 'Unable to extract the reviewed source' }
~~~

### Run the lifecycle

Run all commands from the CEK repository root and pass the same project,
exported source, runtime and intentionally isolated profile each time. Keep
the export path until uninstall is complete. `<project-root>` and
`<isolated-profile>` must exist before CLI calls. Create a new empty profile with
`New-Item -ItemType Directory -Path <isolated-profile>`; do not copy another profile.
The source checkout and CODEX_HOME must not overlap in either direction;
`CEK_SOURCE_PROFILE_OVERLAP` fails before native marketplace/profile commands or managed writes.
On Windows, use ordinary directories for the checkout, project and profile.
Managed paths reject symbolic links and reparse points, including junctions.
See the [complete quickstart](quickstart.md) for safe path preparation.
No authentication is needed for installation or the host probe.

```text
python scripts/cek_lifecycle.py install --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py verify --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py update --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py uninstall --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
python scripts/cek_lifecycle.py verify-clean --repo <exported-source> --project <project-root> --codex-home <isolated-profile> --codex <runtime>/bin/codex.exe
```

Use `--codex-home <path>` only when intentionally managing a non-default Codex profile. The lifecycle never copies `auth.json`, credentials, normal-profile configuration, or user-private skills.

### Bounded Codex lifecycle operations

In the updated source, each managed Codex CLI subprocess has a **120-second
default timeout**. An operator can change the bound for one invocation by adding
`--codex-timeout-seconds 30` to the lifecycle command (positive number,
maximum 900 seconds). The timeout applies to version, marketplace, plugin list,
install, update and removal calls **inside `scripts/cek_lifecycle.py`**. A
failed command exits nonzero and identifies a static phase such as
`CODEX_CLI_TIMEOUT: phase=plugin list; limit=30s`. It does not display raw
command arguments, authentication material, or an environment dump.
Output is drained as the CLI runs. A stream exceeding 1 MiB yields
`CODEX_CLI_OUTPUT_LIMIT` with the phase, and the operation is treated as
uncertain. Inspect the isolated profile before retrying.

On timeout, CEK attempts to terminate the child process tree within a short
cleanup window. On Windows, CEK attaches the child to a Job Object after launch
when allowed, so descendants holding output open can be stopped after the
parent exits. If Windows denies this, CEK tries its existing cleanup path for a
live parent. Descendants may continue running when the operating system denies
cleanup. CEK does not wait for those processes to close their output.
Existing managed-state manifests and user-owned files are preserved. **A native
command may already have partially modified Codex's plugin state.** On a
timeout during an uncertain native mutation, CEK does not perform automatic
marketplace/plugin rollback. When the CLI is responsive, inspect the **isolated**
`CODEX_HOME` and its ownership manifests. Follow the update recovery procedure
below if an update is pending. For other operations, retry `verify`.
Do not blindly rerun `install`, remove plugin cache directories, or copy
credentials from a normal profile. Timeout cleanup is best-effort and is not
a general-purpose process sandbox.

**Release boundary:** The timeout shipped in Beta.2. Bounded output and
recoverable updates were added after Beta.2. Direct shell calls such as
`& $CekCodex plugin list --json`,
`& $CekCodex login status` or `exec` remain outside the lifecycle timeout
wrapper. The beta quickstart's redundant direct plugin-list step can be omitted
because managed `verify` performs enumeration already.

For direct `plugin list --json` or `debug prompt-input` CLI discovery commands,
set `CODEX_HOME` in that child process to the same isolated profile. A prompt-input
preview demonstrates enumeration, not model execution. Do not substitute an
authenticated historical profile. Model workflows require a separately available,
authorized login. Installation and preview alone do not establish model success.

The public CLI preflights the approved binary/host pair and matching version
before lifecycle writes. An unsupported, modified or incomplete runtime fails
closed. Use the reported reason code; do not disable the guard or self-approve
new hashes. Alternative OS/architecture packages are not claimed by this setup.

## Managed plugin setup with Codex CLI 0.173.0

The managed lifecycle accepts the exact Windows x64 0.173.0 npm layout. If you
already have it installed in the default Windows npm location, select its real
executable in PowerShell:

~~~powershell
$CekCodex = Join-Path $env:APPDATA 'npm/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe'
if (-not (Test-Path -LiteralPath $CekCodex -PathType Leaf)) { throw 'Set $CekCodex to the actual 0.173.0 npm layout executable' }
~~~

Pass `$CekCodex` as `--codex` in the [managed lifecycle commands](#run-the-lifecycle).
CEK checks the exact digests of the CLI, Code Mode host, two Windows helpers,
`rg.exe` and the layout manifest before changing the profile. The four Codex
executables match the [official release asset digests](https://api.github.com/repos/openai/codex/releases/tags/rust-v0.173.0).

### Code Mode host preflight on 0.173.0

With Node.js 22 or later on PATH, run the following from the CEK checkout:

~~~powershell
python -B -m scripts.acceptance.native_host_probe --codex $CekCodex
~~~

The probe verifies the complete npm layout and the CLI banner before opening
the host over gRPC on stdio. A verified result includes one JavaScript
evaluation, one fixed tool callback, the canary digest, and a clean exit.
The probe uses a disposable directory and requires no account or model call.
See [runtime compatibility](verification/runtime-compatibility.md#authenticated-windows-task-smoke)
for the separately recorded authenticated 0.173.0 task smoke.

## Ownership contract

Managed operations on an existing profile take an exclusive profile lock.
Update records its source, project and intended asset hashes before requesting
the native reinstall. If interrupted, inspection and removal commands stop with
`CEK_UPDATE_PENDING`. After checking the native state, rerun `update` with the
same source checkout, project and profile to finish the recorded operation.
CEK preserves separately modified reviewer files and refuses a retry when
the source inputs have changed.

| Class | Paths | Mutation rule |
| --- | --- | --- |
| CEK-owned global state | `$CODEX_HOME/codex-engineering-kit.install.json` | Created atomically after a successful install; update requires its exact CEK identity; uninstall removes it only after managed cleanup succeeds. |
| Codex-owned plugin state/cache | Codex CLI marketplace, plugin registry, and returned `plugins/cache/.../codex-engineering-kit/<version>` path | Mutated only through `codex plugin` commands. CEK verifies the returned cache stays below the selected `CODEX_HOME` and hashes the plugin and hook manifests, the hook dispatcher and its state module, and every shipped skill entrypoint. CEK does not recursively delete cache paths itself. |
| CEK-owned project asset | `<project>/.codex/agents/reviewer.toml` plus `<project>/.codex/codex-engineering-kit.install.json` | Provisioned only when absent. Update requires the recorded reviewer hash. Uninstall removes the reviewer only while that hash still matches. |
| User-owned/pre-existing | Existing reviewer, other agents, project files, Codex profile files, and unrelated marketplace entries | Never overwritten or deleted. A reviewer conflict or CEK marketplace name bound to another checkout fails closed. A user-modified managed reviewer is preserved on uninstall. |
| Local runtime/evidence | `.codex-kit/` | Ignored local state governed by its individual schema; it is not installed or removed by this lifecycle. |

Install records whether it added the CEK marketplace. Uninstall removes that marketplace only when the record says CEK added it; a same-root marketplace that predated the managed install survives. Incomplete or malformed ownership state stops destructive cleanup and requires manual inspection.

Uninstall rechecks the marketplace root immediately before any plugin/marketplace removal and confirms that an owned marketplace actually disappeared before deleting lifecycle state. `verify-clean` also fails closed when the CEK marketplace name remains registered; this makes a surviving user-owned marketplace explicit instead of silently calling the profile clean.

## Support boundary

The native plugin packages eight plugin-native skills and default `hooks/hooks.json`; lifecycle verification proves the installed cache matches those shipped files. The unauthenticated boundary is installation, plugin enumeration, skill prompt preview and the bounded native-host probe. A separately recorded, authenticated one-task workflow on main e5dc249 verified real skill reads, native tools, a code fix and a distinct project-local reviewer; see the [beta notes](release/v1.1-beta.1.md). Other model workflows remain untested.

The provisioned reviewer is a Codex-native project-local role. Its file installation does not prove a distinct reviewer executed. Historical 0.153.0 acceptance is not promoted to 0.155.1. The new reviewer observation is independent evidence for one task; hook/compaction coverage is not inferred. Hooks are guardrails, not a sandbox. No Codex Desktop behavior is inferred. See [current and historical boundaries](verification/runtime-compatibility.md).

The PowerShell `scripts/install.ps1`, `scripts/update.ps1`, and `scripts/uninstall.ps1` flow remains a separate ownership-aware installer for six core skills. It does not install the native plugin or provision project-local agents.
