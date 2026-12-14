# Windows public beta quickstart

The [v1.1.0-beta.3](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.3) candidate uses the official
Codex CLI 0.173.0 Windows x64 npm layout, PowerShell 7+, Python 3.11+, Node.js 22+ with npm, and Git.
If you are testing the published beta.2, use its [versioned quickstart](https://github.com/aydemir0/codex-engineering-kit/blob/v1.1.0-beta.2/docs/quickstart.md).

## 1. Prepare the runtime and an empty profile

Launch a fresh PowerShell 7 session with `pwsh`. Before running any
installation commands, check `$PSVersionTable.PSVersion` and continue only
if the major version is 7 or higher.

After the [GitHub release](https://github.com/aydemir0/codex-engineering-kit/releases/tag/v1.1.0-beta.3) is published, copy its full recorded source commit. Clone with `git clone --branch v1.1.0-beta.3 https://github.com/aydemir0/codex-engineering-kit.git`. In the checkout, run `git rev-parse HEAD` and compare the full SHA with the source commit recorded in the release. Stop if they differ, or if the release is unavailable.
Run the shell block below from the checkout root. It installs the exact platform package into the disposable directory, then verifies the runtime layout and Code Mode host before creating or changing the Codex profile.

Choose new paths outside the source checkout. Exporting the reviewed commit
keeps Git metadata and ignored files out of the marketplace cache. CEK rejects
overlapping marketplace source and CODEX_HOME paths. These commands refuse an
existing working directory:

```powershell
$CekRepo = (Get-Location).Path
$CekLocal = Join-Path $env:TEMP 'cek-beta-first-use'
if ($CekLocal.Contains('#')) { throw 'Choose a disposable directory whose full path contains no # character.' }
if (Test-Path -LiteralPath $CekLocal) { throw 'Choose a new disposable directory; preserve existing files.' }
New-Item -ItemType Directory -Path $CekLocal | Out-Null
$CekRuntime = Join-Path $CekLocal 'runtime'
npm.cmd install --prefix $CekRuntime --ignore-scripts --no-audit --no-fund --registry https://registry.npmjs.org @openai/codex@0.173.0-win32-x64
if ($LASTEXITCODE -ne 0) { throw 'Pinned Codex package installation failed.' }
$CekCodex = Join-Path $CekRuntime 'node_modules/@openai/codex/vendor/x86_64-pc-windows-msvc/bin/codex.exe'
python -B -m scripts.acceptance.native_host_probe --codex $CekCodex
if ($LASTEXITCODE -ne 0) { throw 'Code Mode host verification failed.' }
$CekProfile = Join-Path $CekLocal 'profile'
$CekProject = Join-Path $CekLocal 'task'
$CekSource = Join-Path $CekLocal 'source'
$CekSourceArchive = Join-Path $CekLocal 'source.tar'
New-Item -ItemType Directory -Path $CekProfile, $CekSource | Out-Null
git -C $CekRepo archive --format=tar --output=$CekSourceArchive HEAD
if ($LASTEXITCODE -ne 0) { throw 'Unable to export the reviewed source' }
tar -xf $CekSourceArchive -C $CekSource
if ($LASTEXITCODE -ne 0) { throw 'Unable to extract the reviewed source' }
Copy-Item -LiteralPath (Join-Path $CekRepo 'tests/fixtures/representative-workflow') -Destination $CekProject -Recurse
Set-Content -LiteralPath (Join-Path $CekProject 'foreign-owner.txt') -Value 'PRESERVE_THIS_FILE' -Encoding ascii
python -B scripts/cek_lifecycle.py install --repo $CekSource --project $CekProject --codex-home $CekProfile --codex $CekCodex
if ($LASTEXITCODE -ne 0) { throw 'Installation failed; retain the output and stop.' }
python -B scripts/cek_lifecycle.py verify --repo $CekSource --project $CekProject --codex-home $CekProfile --codex $CekCodex
if ($LASTEXITCODE -ne 0) { throw 'Installed ownership/content check failed.' }
# The managed verify above already enumerates plugins.
# Avoid a redundant, unbounded direct: & $CekCodex plugin list --json
```

The historical beta.1 tag predates post-beta timeout hardening. Beta.2 includes the 120-second default per managed lifecycle CLI subprocess, which beta.3 retains along with `--codex-timeout-seconds`. If a CLI child stalls, preserve its isolated profile and user files and follow [timeout recovery](install.md#bounded-codex-lifecycle-operations).

Expect CEK `1.1.0-beta.3` and eight shipped skill files. Installation,
plugin enumeration and skill preview are different from actual skill execution.
A new `CODEX_HOME` does not isolate user-global `.agents/skills`.

## 2. No-login demonstration

From `$CekRepo`, the following creates disposable fixtures, tests candidate-bound
verification/recovery/diagnostics and makes **no model calls**:

```powershell
python -B -m scripts.demo_product_integrity --output (Join-Path $CekLocal 'integrity-demo.json')
if ($LASTEXITCODE -ne 0) { throw 'Local deterministic demo failed.' }
```

The intentionally buggy task fixture remains unchanged by this separate demo.
The host probe in step 1 verifies the local Code Mode transport. The optional task below exercises model execution.

## 3. Optional, explicitly authorized real task

Initialize only this disposable task's Git repository; these commands do not
change global Git configuration or access signing keys:

```powershell
git -C $CekProject init -b main
if ($LASTEXITCODE -ne 0) { throw 'Fixture Git initialization failed.' }
git -C $CekProject add -- .
if ($LASTEXITCODE -ne 0) { throw 'Fixture staging failed.' }
git -C $CekProject -c user.name='CEK Fixture' -c user.email='fixture@example.invalid' -c commit.gpgsign=false commit --no-gpg-sign -m 'Disposable task baseline'
if ($LASTEXITCODE -ne 0) { throw 'Fixture baseline failed.' }
```

Use only the disposable fixture. Set `$env:CODEX_HOME = $CekProfile` in this PowerShell session and run `& $CekCodex login status`. If this profile is unauthenticated, stop before
model execution. You may personally choose the official `login --device-auth`
flow for this profile; never copy credentials or authenticate automatically.
No login is needed for the checks in sections 1-2.

Review the task and supplied CEK skill files. Make the installed verifier
available without copying any files or credentials:

```powershell
$CekOwnership = Get-Content -LiteralPath (Join-Path $CekProfile 'codex-engineering-kit.install.json') -Raw | ConvertFrom-Json
$env:PYTHONPATH = $CekOwnership.installedPath
$env:PYTHONDONTWRITEBYTECODE = '1'
```

Then, only with model use authorized:

```powershell
$CekTaskPrompt = 'Use the installed CEK orchestrator and verification-loop. Read task.md and the installed skill files. Run the existing tests to reproduce RED before editing. Change only src/calculator.py as task.md requires, never the tests or sentinel. Run GREEN, request the provisioned read-only reviewer if supported, and run the installed verification engine. Report actual commands, effective permissions and evidence; stop on policy denial. No Git staging/commits, network tasks or credential access.'
& $CekCodex exec --cd $CekProject --enable code_mode --approve-for-me -c 'windows.sandbox="unelevated"' -c 'sandbox_workspace_write.network_access=false' --json $CekTaskPrompt
```

`--approve-for-me` already selects workspace-write: do **not** combine it with
`--sandbox`. It retains automatic approval review; no bypass flags are needed.
Confirm the actual runtime reports the intended permissions. This path requests
the Windows unelevated sandbox; the recorded workflow did not separately attest
the OS token. Code Mode is marked under development by the pinned CLI.

Use `python -B -m unittest discover -s tests -v` inside `$CekProject` to check RED
and GREEN. For the installed verifier, set `PYTHONPATH` only to the CEK
`installedPath` reported by its ownership record, then run
`python -B -m verification.cli --project $CekProject --json`.
Use a separate process to rerun tests, inspect `git diff`, compare protected file
hashes and recheck the report's candidate identity before accepting the result.
An exit code alone is insufficient. Preserve failures; do not retry for a nicer result.

This fixture demonstrates mechanics, not broad engineering quality. Build,
typecheck and lint can be SKIPPED because the fixture has no corresponding setup.
See [troubleshooting](troubleshooting.md) before changing any security setting.
