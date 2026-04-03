# Output

Derived CSVs, plots, and review lists produced by
`scripts/plot_author_age_by_publication_year.R`.

Main output families:

- `author_age_at_publication.*`: all collected works with valid author and
  publication years
- `author_age_at_major_work_publication.*`: broader hand-picked major-work
  subset from `authors_subjective_canon.tsv`, plus the small-oeuvre fallback
- `author_age_at_most_famous_novel.*`: one subjectively chosen title per
  author
- `author_age_at_subjective_decade_canon_*`: smaller decade-balanced subset
  from `works_subjective_decade_canon.tsv`
- `*_annotated_*.txt`: plain-text checks for the oldest or youngest cases that
  are most likely to need review

These files are tracked because they are part of the working analysis record,
including the figures and spot-check lists used while refining the blog-post
dataset.
