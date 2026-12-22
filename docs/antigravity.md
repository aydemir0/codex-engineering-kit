# CEK in Google Antigravity

CEK Workflows provides a short engineering rule, `/cek-plan`, `/cek-verify`, `/cek-review`, and a read-only `cek-reviewer` subagent. The package bundles the existing Python verifier, so its reports use the same candidate and test-coverage logic as CEK in Codex.

## Build and install locally

From the CEK checkout in PowerShell, use Python 3.11+, Git and an Antigravity CLI with plugin support. The following uses a new directory under `TEMP`:

```powershell
$package = Join-Path $env:TEMP ('cek-workflows-' + (New-Guid).ToString('N'))
python -B scripts/package_antigravity.py --output $package
if ($LASTEXITCODE -ne 0) { throw 'CEK packaging failed.' }
agy plugin validate --strict $package
if ($LASTEXITCODE -ne 0) { throw 'Antigravity plugin validation failed.' }
agy plugin install $package
if ($LASTEXITCODE -ne 0) { throw 'Antigravity plugin installation failed.' }
agy plugin list
```

Start a new Antigravity conversation in your project. Try `/cek-plan` for a larger change, `/cek-verify` after editing, and `/cek-review` for a focused review. The short rule applies to routine work while the plugin is enabled. The verifier runs commands from the repository you select under Antigravity's usual terminal permissions.

To turn off the globally installed plugin, run `agy plugin disable cek-workflows`.

## Use CEK in a single project

Build the package from the CEK checkout into your project's `.agents/plugins/cek-workflows` folder. Replace the example project path with your own.

```powershell
$project = 'C:\path\to\your-project'
python -B scripts/package_antigravity.py --output (Join-Path $project '.agents\plugins\cek-workflows')
```

Open that folder as a project in the Antigravity App. In a new conversation, type `/cek` to check that all three commands appear under **CEK Workflows**.

This package covers the Antigravity planning, verification and review workflow. Codex-specific lifecycle hooks and Code Mode have their own compatibility records.

## Known limits

- The rule and skills are guidance that Antigravity loads into a conversation. The package has no blocking hook, so it does not enforce verification on every edit.
- Setup and live `/cek-plan` and `/cek-review` runs were observed with Antigravity CLI 1.5.23 on Windows. The packaged verifier was run directly; a complete model-driven `/cek-verify` run has not been recorded.
- The verifier writes its latest report to `.codex-kit/verification/latest.json` in the verified project. Add `.codex-kit/` to that project's `.gitignore`.
- In a single-project installation, the plugin files count as part of the verified candidate. Updating the plugin changes the candidate digest.
