# author_age

Estimate author ages at publication for a hand-curated fiction canon and
render derived tables and scatter plots.

## What This Repository Contains

The repo combines three layers of material:

- source inputs in the project root such as `authors_by_decade.txt`,
  `authors_manual_major_works.tsv`, `authors_subjective_canon.tsv`, and
  `works_subjective_decade_canon.tsv`
- collected and curated author/work tables such as
  `authors_wikipedia_years.csv`, `author_major_fiction_works.csv`, and
  `authors_wikipedia_years_curated.csv`
- derived analysis artifacts under `output/`

The top level stays intentionally flat because the source and curated tables
are part of the working record, not disposable intermediate files.

## Getting Started

Run everything from the project root, either in the included
`author_age.Rproj` or from a terminal opened in this folder.

Dependencies:

- Python 3 with the standard library only for the collection and curation
  scripts
- R packages: `readr`, `dplyr`, `stringr`, `tidyr`, `ggplot2`

## Rebuild Workflow

Run the scripts in this order when refreshing data or outputs:

1. `python3 scripts/fetch_author_years.py`
2. `python3 scripts/build_curated_author_works.py`
3. `Rscript scripts/plot_author_age_by_publication_year.R`

Stage details:

1. `fetch_author_years.py` reads `authors_by_decade.txt`, refreshes
   `authors_unique.txt`, `authors_wikipedia_years.csv`, and
   `author_major_fiction_works.csv`, and updates rebuildable caches under
   `.cache/`.
2. `build_curated_author_works.py` merges the raw online export with
   `authors_manual_major_works.tsv` and writes
   `authors_wikipedia_years_curated.csv`.
3. `plot_author_age_by_publication_year.R` joins work publication years to
   author birth years and writes the derived CSVs, plots, and annotation text
   files under `output/`.

## Layout Guide

- `scripts/`: workflow scripts; see `scripts/README.md` for a quick guide
- `output/`: derived analysis artifacts kept in version control as part of the
  project record
- `.cache/`: rebuildable Wikipedia and Wikidata responses; ignored from git
- root-level `.csv`, `.tsv`, and `.txt` files: durable source and curated
  analysis inputs

## Practical Notes

- Generated outputs under `output/` are intentionally tracked.
- Local caches, RStudio state, Codex state, and Python bytecode are ignored via
  `.gitignore`.
- If you change the workflow or interpretation of a file family, update both
  `README.md` and `changelog.md`.
