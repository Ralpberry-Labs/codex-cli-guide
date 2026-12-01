---
name: release-notes
description: Write user-facing release notes from git history since the last tag. Use when asked for release notes, a changelog entry or "what changed since vX". Do not use for commit messages or PR descriptions.
---

# Release notes

1. Find the previous tag: `git describe --tags --abbrev=0`.
2. List changes: `git log <tag>..HEAD --no-merges --pretty=format:'%h %s'`.
3. Group entries into **Features**, **Fixes**, **Performance**, **Docs**, **Internal**.
   Drop internal-only items (CI, refactors with no user impact) unless asked.
4. Rewrite each entry for users: what changed and why it matters, not how.
5. Match the style of the most recent entry in `CHANGELOG.md` if it exists.
6. Output Markdown only. Do not edit files unless the user asked you to update `CHANGELOG.md`.
