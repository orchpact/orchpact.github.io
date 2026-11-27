# Orchpact website instructions

This independent repository contains the official project and documentation site for https://orchpact.github.io/. Python-Markdown publishes static pages. React and local shadcn/ui components enhance interactive controls. Rebuild the included bundles with npm when editing frontend sources. Static page generation and hosting use the checked-in assets.

- Follow [the Orchpact visual identity standard](design/identity/README.md) for new or refactored public pages, documentation, search, diagrams and sharing assets. Use the semantic CSS roles and approved indigo/lime assets from the local, versioned kit. Run `python3 design/identity/validate.py` when updating it. Keep the content, links and mobile navigation usable without JavaScript. Use local shadcn/ui components for interactive React views.
- Maintain tutorials in content/tutorials and technical reference and design pages in content/reference. When documenting behavior changes, check the orchpact/orchpact implementation, contracts and tests. Only pages with a navigation source field are upstream snapshots; do not hand-edit those files.
- Sync the retained upstream pages only from an explicit clean source checkout. source-docs.json records that commit and the snapshot hashes. Never fetch a moving main branch during the build.
- Run uv sync --frozen, uv run python scripts/build.py, uv run python scripts/check.py, uv run python -m unittest discover -s tests and node --check src/assets/docs.js after relevant changes.
- dist is generated and ignored. GitHub Pages builds this repository alone; do not add adjacent checkout dependencies to build or CI.
- Never commit .env, tokens, private keys, user content, runtime data or deployment identities from other hosting providers. Do not connect this website to a user's admin API.
- Use Conventional Commits as described in CONTRIBUTING.md. Keep source links and documentation provenance accurate. Synthetic demos illustrate mechanisms, not real model quality.
