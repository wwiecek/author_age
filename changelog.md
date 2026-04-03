# Changelog

## 2026-04-03
- Rewrote the top-level `README.md` around the actual blog-post question and
  workflow, cutting redundant onboarding detail and clarifying that the repo is
  a working record built from a decade-balanced seed panel plus manual
  curation.
- Tightened `output/README.md` so the main output families map more clearly to
  the project's raw, subjective-major-work, and decade-balanced subsets.
- Cleaned the repo for its first real commit by expanding `.gitignore` for
  common local-state files and removing unneeded local junk before staging.
- Reworked `README.md` into a more usable onboarding document with a clearer
  explanation of the repository layers, rebuild order, and practical workflow
  conventions for new users.
- Expanded `output/README.md` so the major output families and annotation text
  files are easier to interpret without reading the plotting script first.
- Added `scripts/README.md` as a quick guide to the workflow scripts and the
  files each stage produces.

## 2026-03-30
- Added a top-level `README.md` describing the current data files, workflow,
  dependencies, and repository conventions.
- Replaced the placeholder `AGENTS.md` guidance with project-specific notes
  for this analysis repo, including the actual workflow commands and artifact
  handling conventions.
- Added `.gitignore` entries for local RStudio state, rebuildable caches, and
  Python bytecode in preparation for initializing the project as a git repo.

## 2026-03-25
- Removed `The Man Who Laughs`, `Confessions of Felix Krull`, `Baudolino`,
  and `Judas` from the subjective `major_work_titles` selections in
  `authors_subjective_canon.tsv`, then regenerated the major-work outputs.
- Removed `Alice's Adventures in Wonderland retold in words of one syllable`
  from the Lewis Carroll source rows and regenerated derived outputs so the
  work no longer appears in the main dataset or the `65+` annotation artifacts.
- Added `works_subjective_decade_canon.tsv`, a hand-picked work-level canon
  subset that targets roughly 10 works per decade while keeping the list
  anchored on obvious canonical titles where possible.
- Extended `scripts/plot_author_age_by_publication_year.R` to render a second
  output family from the decade-canon subset:
  `author_age_at_subjective_decade_canon_publication.*`,
  `author_age_at_subjective_decade_canon_major_work_publication.*`, and
  `author_age_at_subjective_decade_canon_most_famous_novel.*`.
- Added `output/author_age_at_major_work_publication_annotated_65_plus.png`,
  which annotates the full subjective-major-works plot for all points above
  age 65 with ordered non-crossing guide lines and abbreviated author labels.
- Added `output/author_age_at_major_work_publication_highlighted_65_plus.png`,
  a companion version of the main subjective-major-works plot that keeps the
  highlighted `65+` points but omits annotation text.
- Added
  `output/author_age_at_subjective_decade_canon_major_work_publication_annotated_65_plus.png`,
  which annotates every major-work point above age 65 with angled labels and
  connector lines placed above the point cloud.
- Fixed the `David Mitchell` birth-year lookup in
  `authors_wikipedia_years.csv` and `authors_wikipedia_years_curated.csv` so
  `Cloud Atlas` stays in the derived 2000s decade-canon plot data.

## 2026-03-21
- Added `authors_manual_major_works.tsv`, a hand-curated author-by-author
  supplement of major fiction works added from background knowledge rather than
  the earlier online pull.
- Added `scripts/build_curated_author_works.py` to merge the raw online export
  with the manual supplement while keeping provenance explicit.
- Built `authors_wikipedia_years_curated.csv`, which preserves the original
  `major_fiction_works` column as the online-derived list and adds separate
  `major_fiction_works_added_by_knowledge` and `major_fiction_works_curated`
  columns.
- Added `scripts/plot_author_age_by_publication_year.R` to join work-level
  publication years to author birth years, save a plotting table, and render a
  basic publication-year versus author-age scatter plot.
- Added `output/README.md` and generated derived artifacts under `output/`.
- Added `authors_subjective_canon.tsv` with a hand-curated major-works subset
  and one subjective most-famous-novel choice per author where that framing
  made sense.
- Extended `scripts/plot_author_age_by_publication_year.R` to render three
  outputs: all works, subjective major works only, and one most-famous novel
  per author.

## 2026-03-17
- Expanded `authors_by_decade.txt` from 10 to 20 names per period.
- Added `scripts/fetch_author_years.py` to derive a unique author list and
  resolve birth and death years from Wikipedia/Wikidata.
- Planned output files: `authors_unique.txt` and
  `authors_wikipedia_years.csv`.
