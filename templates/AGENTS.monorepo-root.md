# AGENTS.md (monorepo root)

This repository contains several packages. Each package may have its own AGENTS.md
with more specific rules; those take precedence for work inside that package.

## Layout
- `apps/web`: frontend (see apps/web/AGENTS.md)
- `apps/api`: backend service (see apps/api/AGENTS.md)
- `packages/*`: shared libraries

## Workspace commands
- Install everything: `pnpm install`
- Run checks for one package: `pnpm --filter <name> test`
- Run all checks before finishing: `pnpm -r lint && pnpm -r test`

## Cross-package rules
- Shared types live in `packages/types`; do not duplicate them.
- A change to a shared package must include updates to its dependents in the same change.
