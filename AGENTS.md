# Agent instructions

- Read the [project context](docs/PROJECT_CONTEXT.md) before changing behavior. Use the [handoff guide](docs/HANDOFF.md) for setup and verification.
- Run `git status --short --branch` before editing. Preserve existing changes in the workspace.
- Work with fictional data. Keep real documents, recovery files, passwords, and credentials out of commits, logs, and test materials.
- Keep the standard workflow runnable locally without Ollama. Use the existing Docker profile for the language model.
- Preserve labels and surrounding text when detecting sensitive values. Use the sample in `esempi/` to verify changes.
- When changing recovery, verify that previously generated JSON files still work. The recovery format version is independent of the app version.
- Update the [changelog](CHANGELOG.md) for user-visible changes and the project documentation when workflows or constraints change. Follow the [release process](docs/RELEASING.md) for releases.
