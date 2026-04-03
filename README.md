# author_age

_WW: This repo was entirely written for me by Codex, with many iterations, but surely also with many mistakes. Corrections and contributions welcome._

Working repo behind the blog post
["What major works of literature were written after age of 85? 75? 65?!"](https://statmodeling.stat.columbia.edu/2026/03/25/what-major-works-of-literature-were-written-after-age-of-85-75-65/).

The core question is simple: how old were major fiction writers when they
published their notable works, and how many plausibly canonical late works are
there once you look past minor or doubtful cases?

The current working dataset has 201 unique authors and 2,132 collected works.
It starts from a decade-balanced seed list of authors, pulls metadata from
Wikipedia and Wikidata, then adds manual curation where the online pull is thin
or wrong. The repo is a working record, not a definitive canon.

## Main Files

- `authors_by_decade.txt`: seed panel of canonically prominent fiction authors
  by decade
- `authors_wikipedia_years.csv`: birth/death years and raw online-derived work
  lists
- `authors_manual_major_works.tsv`: manual additions to the raw work lists
- `authors_wikipedia_years_curated.csv`: merged author table used downstream
- `authors_subjective_canon.tsv`: hand-picked major works plus one
  `most_famous_novel` choice per author
- `works_subjective_decade_canon.tsv`: smaller decade-balanced work subset for
  more selective plots
- `output/`: derived CSVs, plots, and annotation text files

## Rebuild

Run from the project root:

1. `python3 scripts/fetch_author_years.py`
2. `python3 scripts/build_curated_author_works.py`
3. `Rscript scripts/plot_author_age_by_publication_year.R`

Requirements are modest: Python 3 standard library only for collection and
curation, plus R packages `readr`, `dplyr`, `stringr`, `tidyr`, and `ggplot2`.

## Notes

- `output/` is versioned because the plots and review lists are part of the
  analysis record.
- `.cache/` is rebuildable local state for Wikipedia/Wikidata requests.
- The subjective canon files encode judgment calls and may change as obvious
  false positives or omissions are found.
