# Scripts

Workflow scripts are meant to be run from the project root.

- `fetch_author_years.py`: resolve authors from `authors_by_decade.txt`,
  collect author-year metadata plus major-fiction work lists, and refresh
  `.cache/`
- `build_curated_author_works.py`: merge the raw online work list with
  `authors_manual_major_works.tsv` and write
  `authors_wikipedia_years_curated.csv`
- `plot_author_age_by_publication_year.R`: join curated author data to work
  publication years and rebuild the derived CSVs, plots, and annotation text
  files under `output/`

The intended rebuild order is the same as in the top-level `README.md`:

1. `python3 scripts/fetch_author_years.py`
2. `python3 scripts/build_curated_author_works.py`
3. `Rscript scripts/plot_author_age_by_publication_year.R`
