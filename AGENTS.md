# Codex Project Instructions

Before changing this repository, read `CONTEXT.md` for domain language and context.
Development workflow and security rules are maintained in this file.

## Required workflow

- Commit every completed code change before ending the task. Do not leave Codex-authored code changes only in the working tree.
- Keep commits focused and stage only files that belong to the current task. Never include unrelated pre-existing changes.
- Before every commit, inspect `git status` and the staged diff.
- Never commit secrets or sensitive information, including API keys, access tokens, passwords, private keys, credentials, or populated environment files. Use environment variables and redacted example placeholders instead.
- Supply sensitive values through environment variables or secure secret management; example files must use explicit placeholders.
- If sensitive information is found, stop it from being committed, remove it from the change, and tell the user if the exposed credential may need rotation.

## npm releases

Read `docs/npm-release.md` before building or publishing npm packages. For a
local build, follow only the local build, test, version-consistency, and package
inspection requirements. Release-only prerequisites, pushes, tags, authentication,
and publishing apply only when the user’s task includes a release. Reading the
manual or requesting a build does not authorize publishing.
Never publish only the launcher package, and never print or commit npm
credentials.
