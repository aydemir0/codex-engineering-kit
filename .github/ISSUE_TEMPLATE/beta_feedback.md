---
name: External beta test feedback
about: Report CEK first-use experience, including successful, failed or blocked attempts
title: "[Beta feedback] "
---

Please follow the [external tester guide](https://github.com/aydemir0/codex-engineering-kit/blob/main/docs/beta-tester-guide.md) for the release you are testing. Participation is voluntary. Report only what you personally observed; incomplete and negative results are valuable.

**Privacy:** This issue is public. Do not include credentials, auth files, environment dumps, private paths or source code, personal identifiers, raw prompts or session logs. Use sanitized error classes/messages and synthetic reproductions. Report suspected vulnerabilities privately using [SECURITY.md](https://github.com/aydemir0/codex-engineering-kit/blob/main/SECURITY.md).

## Environment and test identity

- Optional nonidentifying tester alias:
- CEK release/tag:
- Exact checkout commit:
- Windows version/build and architecture:
- PowerShell version:
- Python version:
- Git version:
- Codex CLI version and package source (no private URLs):
- Track: A only / A + optional B / setup notes only
- Disposable project, runtime and Codex profile used: yes / no / not reached

## Track A — credentials-free

Use PASS / FAIL / BLOCKED / NOT_RUN. Do not treat an unattempted step as PASS.

| Step | Outcome | Sanitized note (optional) |
| --- | --- | --- |
| Prerequisite/version checks | NOT_RUN | |
| Installation | NOT_RUN | |
| Plugin discovery | NOT_RUN | |
| Native host probe | NOT_RUN | |
| Deterministic integrity demo | NOT_RUN | |

- First observed outcome (PASS / FAIL / BLOCKED / NOT_RUN):
- Time to first success or first blocker (minutes, excluding idle time if known):
- First confusing instruction or blocker:
- Reproduction steps (optional, sanitized):
- Exit code / verification digest (optional):

## Track B — optional authenticated model task

Only attempt after Track A passes and if you independently choose to authenticate and consume model tokens in the isolated synthetic fixture. Otherwise leave as NOT_RUN.

| Step | Outcome |
| --- | --- |
| RED | NOT_RUN |
| File edit | NOT_RUN |
| GREEN | NOT_RUN |
| Verifier result | NOT_RUN |
| Independent checks | NOT_RUN |

## Experience

- What was useful or confusing?
- Would you use CEK for another task? Yes / no / unsure; why?
- One improvement that would matter most:
- Related issue or public reproduction link (optional):

Do not bypass version, integrity or security guards to complete a test. This is exploratory first-use feedback, not a benchmark or a general reliability claim.
