# CEK Workflows

A small Antigravity plugin for Codex Engineering Kit's engineering workflow. The plugin activates a short engineering rule and provides three commands.

| Command | Use |
| --- | --- |
| `/cek-plan` | Plan a change that spans files or affects an existing interface |
| `/cek-verify` | Run the shared CEK verifier in the current project |
| `/cek-review` | Review a change with the bundled read-only reviewer |

Python 3.11+ and Git are required for the verifier on Windows. Run the verifier through Antigravity's normal terminal permissions. It runs the target repository's own project commands. The plugin includes no startup hooks or remote services.
