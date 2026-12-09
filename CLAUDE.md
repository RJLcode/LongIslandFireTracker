# Claude Code Instructions

- Always bump the patch version in index.html, README.md, and CHANGELOG.md when making changes
- Update the relevant tab description in README.md if the change affects a tab's behavior
- Add a dated entry to CHANGELOG.md for every index.html change
- .gitignore is present — do not commit node_modules or other ignored files
- `fires.json` data-only fixes can be committed directly to `main`
- Whenever `fires.json` data changes, update `metadata.last_updated` to that change's date — it drives the footer's "Data updated" date and the load-time validation
- After each monthly data update, check the departments on each county's Overview "Most active" list and Department Records tiles against the `LOGO` map in index.html, and report any that need a logo (see the "Department logos" section of README.md)
- Version format is `vMAJOR.MINOR.PATCH` — bug fixes and cosmetic changes are PATCH only
