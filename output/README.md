# Output

This folder stores derived CSVs, plots, and annotation text files produced by
`scripts/plot_author_age_by_publication_year.R`.

Current output families:

- `author_age_at_publication.*`: all collected works with valid author birth
  and publication years
- `author_age_at_major_work_publication.*`: subjective major-work subset plus
  the small-oeuvre fallback used by the plotting script
- `author_age_at_most_famous_novel.*`: one hand-selected title per author
- `author_age_at_subjective_decade_canon_*`: outputs restricted to the smaller
  decade-balanced work canon
- `*_annotated_*.txt`: plain-text label lists used to review extreme-age cases

These outputs are kept in version control because they are part of the working
analysis record rather than disposable build products.
