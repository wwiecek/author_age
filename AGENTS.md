# Repository Guidelines

## Project Structure & Module Organization
This project is an analysis repo rather than a package. Keep the top level
centered on durable source data and derived artifacts:

- `scripts/` for workflow scripts
- `output/` for saved tables, plots, and annotation files
- `.cache/` for rebuildable Wikipedia/Wikidata response caches
- root-level `.csv`, `.tsv`, and `.txt` files for source and curated inputs

Prefer script-first organization. If reusable R helpers start to matter across
multiple scripts, add small shared files under `R/` and `source()` them near
the top of analysis scripts.

## Build, Test, and Development Commands
Run commands from the RStudio project root:

- `python3 scripts/fetch_author_years.py` to refresh author metadata and raw
  work lists from Wikipedia/Wikidata
- `python3 scripts/build_curated_author_works.py` to merge manual work
  additions into the curated author table
- `Rscript scripts/plot_author_age_by_publication_year.R` to rebuild the
  derived tables and figures in `output/`

There is no formal automated test suite yet. For changes to existing scripts,
re-run the affected workflow stage unless the runtime would be unusually long.

## Coding Style & Naming Conventions
For R work, follow the project-level preferences in the parent instructions:

- use concise tidyverse-first code
- use descriptive snake_case names
- use `<-` for assignment and `TRUE` / `FALSE`
- keep scripts linear and workflow-oriented

For Python, keep the current standard-library style unless a dependency is
introduced for a clear reason. Favor small, explicit functions and predictable
file-level scripts over abstraction-heavy design.

## Data & Artifact Handling
- Treat `.cache/` as rebuildable local state and keep it out of git.
- Keep generated outputs under `output/` tracked unless there is a specific
  reason to stop versioning a file family.
- After cleaning or reshaping analysis data in R, prefer an explicit schema
  lock with `transmute()` or a narrow `select()` before saving.

## Documentation & Changelog
- Keep `README.md` current when the workflow, inputs, or outputs change.
- Record major workflow or interpretation changes in `changelog.md`.
- When adding a new exploratory subfolder, include a minimal `README.md`.
