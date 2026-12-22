# CEK engineering workflow

- Answer simple questions and handle small tasks directly. Open only the files needed for the request.
- For implementation, inspect the workspace instructions and affected entry points. Preserve existing behavior, make a focused change, and check the result through the feature's normal path.
- Use `/cek-plan` when a change spans components, changes an interface, or needs a rollout or rollback choice.
- Use `/cek-verify` for meaningful code changes when the repository and its test commands are trusted. Treat missing or skipped checks as incomplete evidence. Base readiness on observed results for the current candidate.
- Use `/cek-review` for an explicit review or a change with material regression risk. Give the reviewer a bounded scope and the relevant evidence. The reviewer inspects sources with read-only tools.
- Report the outcome and any remaining blocker succinctly. Follow the user's instructions and the workspace's tool permissions.
