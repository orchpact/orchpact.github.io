# Contributing

Use Python 3.11–3.13 and uv for static content. Rebuild React and shadcn/ui components with Node 22.13+ and npm. Run the build, link checker, Python tests and Node tests described in README.md. Maintain user and developer documentation here. Verify behavior against the product repository's implementation, contracts and tests. Route tutorials through `content/tutorials/`, reference through `content/reference/`, and planning through `content/reference/design/`.

Use Conventional Commits: `type(scope): description`, at most 72 characters, with optional scope. Allowed types: build, chore, ci, docs, feat, fix, perf, refactor, revert, style, test.

Examples: `docs: clarify workflow installation`, `fix(search): preserve keyboard focus`, `ci: validate documentation links`. Keep each commit focused on one coherent change. PR titles follow the same format for squash merges. Enable the hook with `git config core.hooksPath .githooks`; validate a range using `python3 scripts/check_commits.py --base BASE_SHA --head HEAD`.

Use the versioned visual identity, accessible controls and mobile navigation. Never connect this static website to a user instance or commit secrets and runtime data. The project uses MIT; preserve third-party notices.
