# Build publication-year versus author-age plotting tables.
# Save plots for the full work table, the manual canon subset, and
# one subjectively chosen most famous novel per author.

library(readr)
library(dplyr)
library(stringr)
library(tidyr)
library(ggplot2)

# Paths -----

works_path <- "author_major_fiction_works.csv"
authors_path <- "authors_wikipedia_years_curated.csv"
canon_path <- "authors_subjective_canon.tsv"
decade_canon_path <- "works_subjective_decade_canon.tsv"

all_plot_data_path <- "output/author_age_at_publication.csv"
all_plot_path <- "output/author_age_at_publication.png"
all_annotated_labels_80_plus_path <- "output/author_age_at_publication_annotated_80_plus.txt"
major_plot_data_path <- "output/author_age_at_major_work_publication.csv"
major_plot_path <- "output/author_age_at_major_work_publication.png"
major_annotated_plot_path <- "output/author_age_at_major_work_publication_annotated_65_plus.png"
major_highlighted_plot_path <- "output/author_age_at_major_work_publication_highlighted_65_plus.png"
major_annotated_labels_path <- "output/author_age_at_major_work_publication_annotated_65_plus.txt"
major_under_30_labels_path <- "output/author_age_at_major_work_publication_under_30.txt"
famous_plot_data_path <- "output/author_age_at_most_famous_novel.csv"
famous_plot_path <- "output/author_age_at_most_famous_novel.png"

decade_all_plot_data_path <- "output/author_age_at_subjective_decade_canon_publication.csv"
decade_all_plot_path <- "output/author_age_at_subjective_decade_canon_publication.png"
decade_major_plot_data_path <- "output/author_age_at_subjective_decade_canon_major_work_publication.csv"
decade_major_plot_path <- "output/author_age_at_subjective_decade_canon_major_work_publication.png"
decade_major_annotated_plot_path <- "output/author_age_at_subjective_decade_canon_major_work_publication_annotated_65_plus.png"
decade_famous_plot_data_path <- "output/author_age_at_subjective_decade_canon_most_famous_novel.csv"
decade_famous_plot_path <- "output/author_age_at_subjective_decade_canon_most_famous_novel.png"

# Render selection -----

render_targets <- commandArgs(trailingOnly = TRUE)

# Helpers -----

normalize_title <- function(x) {
  x %>%
    iconv(to = "ASCII//TRANSLIT") %>%
    tolower() %>%
    str_replace_all("&", " and ") %>%
    str_replace_all("[^a-z0-9]+", " ") %>%
    str_squish()
}

is_title_match <- function(selected_title, work_title) {
  selected_norm <- normalize_title(selected_title)
  work_norm <- normalize_title(work_title)

  if (selected_norm == "" || work_norm == "") {
    return(FALSE)
  }

  if (selected_norm == work_norm) {
    return(TRUE)
  }

  shorter <- selected_norm
  longer <- work_norm
  if (nchar(shorter) > nchar(longer)) {
    shorter <- work_norm
    longer <- selected_norm
  }

  if (str_count(shorter, "\\S+") >= 2 &&
      str_detect(paste0(" ", longer, " "), fixed(paste0(" ", shorter, " ")))) {
    return(TRUE)
  }

  shorter_words <- str_split(shorter, " ", simplify = TRUE)
  shorter_words <- shorter_words[shorter_words != ""]
  if (length(shorter_words) >= 2 &&
      all(shorter_words %in% str_split(longer, " ", simplify = TRUE))) {
    return(TRUE)
  }

  FALSE
}

add_author_ages <- function(work_table, birth_years) {
  work_table %>%
    left_join(birth_years, by = "author_name") %>%
    filter(!is.na(publication_year), !is.na(birth_year)) %>%
    mutate(author_age_at_publication = publication_year - birth_year) %>%
    filter(author_age_at_publication >= 0) %>%
    distinct(author_name, work_title, publication_year, .keep_all = TRUE) %>%
    arrange(publication_year, author_name, work_title)
}

build_basic_plot <- function(data, title, subtitle, caption, base_size = 12) {
  ggplot(data, aes(x = publication_year, y = author_age_at_publication)) +
    geom_point(alpha = 0.5, size = 1.6, color = "#1b6ca8") +
    geom_smooth(
      method = "loess",
      se = FALSE,
      linewidth = 0.8,
      color = "#d95f02"
    ) +
    labs(
      title = title,
      subtitle = subtitle,
      x = "Publication year",
      y = "Author age at publication",
      caption = caption
    ) +
    theme_minimal(base_size = base_size)
}

should_render <- function(target) {
  length(render_targets) == 0 || target %in% render_targets
}

build_selected_major_titles <- function(canon) {
  canon %>%
    filter(!is.na(major_work_titles), major_work_titles != "") %>%
    separate_rows(major_work_titles, sep = "\\|") %>%
    mutate(major_work_title = str_squish(major_work_titles)) %>%
    select(author_name, major_work_title)
}

build_major_plot_data <- function(
  works_with_ages,
  selected_major_titles,
  include_small_oeuvre_fallback = TRUE
) {
  major_matches <- works_with_ages %>%
    inner_join(
      selected_major_titles,
      by = "author_name",
      relationship = "many-to-many"
    ) %>%
    rowwise() %>%
    mutate(is_selected_major_work = is_title_match(major_work_title, work_title)) %>%
    ungroup() %>%
    filter(is_selected_major_work) %>%
    mutate(selection_source = "subjective_major_work_list") %>%
    select(-major_work_title, -is_selected_major_work)

  if (!include_small_oeuvre_fallback) {
    return(
      major_matches %>%
        distinct(author_name, work_title, publication_year, .keep_all = TRUE) %>%
        arrange(publication_year, author_name, work_title)
    )
  }

  fallback_major_works <- works_with_ages %>%
    add_count(author_name, name = "n_author_works") %>%
    filter(
      n_author_works <= 4,
      !author_name %in% unique(selected_major_titles$author_name)
    ) %>%
    mutate(selection_source = "all_works_for_small_oeuvre")

  bind_rows(major_matches, fallback_major_works) %>%
    distinct(author_name, work_title, publication_year, .keep_all = TRUE) %>%
    arrange(publication_year, author_name, work_title)
}

build_famous_novel_plot_data <- function(canon, birth_years, allowed_authors = NULL) {
  famous_data <- canon %>%
    transmute(
      author_name,
      work_title = most_famous_novel,
      publication_year = suppressWarnings(as.integer(most_famous_novel_publication_year))
    ) %>%
    filter(!is.na(work_title), work_title != "", !is.na(publication_year))

  if (!is.null(allowed_authors)) {
    famous_data <- famous_data %>%
      filter(author_name %in% allowed_authors)
  }

  add_author_ages(famous_data, birth_years)
}

abbreviate_author_name <- function(author_name) {
  parts <- str_split(str_squish(author_name), "\\s+", simplify = TRUE)
  parts <- parts[parts != ""]

  if (length(parts) <= 1) {
    return(author_name)
  }

  surname <- parts[length(parts)]
  initials <- parts[-length(parts)] %>%
    str_sub(1, 1) %>%
    str_to_upper() %>%
    paste0(".", collapse = " ")

  str_squish(paste(initials, surname))
}

escape_plotmath_string <- function(text) {
  text %>%
    str_replace_all("\\\\", "\\\\\\\\") %>%
    str_replace_all('"', "\\\\\"")
}

build_plotmath_label <- function(author_name, work_title, author_age_at_publication) {
  author_label <- abbreviate_author_name(author_name)
  age_label <- as.integer(round(author_age_at_publication))

  paste0(
    'plain("', escape_plotmath_string(author_label), ' (', age_label, ')")'
  )
}

build_plain_annotation_label <- function(
  author_name,
  work_title,
  publication_year,
  author_age_at_publication
) {
  author_label <- abbreviate_author_name(author_name)
  age_label <- as.integer(round(author_age_at_publication))

  paste0(
    publication_year,
    " - ",
    author_label,
    " ",
    work_title,
    " (",
    age_label,
    ")"
  )
}

build_annotation_labels <- function(data, age_cutoff, inclusive = FALSE) {
  filtered_data <- data %>%
    {
      if (inclusive) {
        filter(., author_age_at_publication >= age_cutoff)
      } else {
        filter(., author_age_at_publication > age_cutoff)
      }
    } %>%
    arrange(publication_year, author_age_at_publication, author_name, work_title)

  filtered_data %>%
    transmute(
      label = mapply(
        build_plain_annotation_label,
        author_name,
        work_title,
        publication_year,
        author_age_at_publication
      )
    ) %>%
    pull(label)
}

build_labels_before_age <- function(data, age_cutoff) {
  data %>%
    filter(author_age_at_publication < age_cutoff) %>%
    arrange(publication_year, author_age_at_publication, author_name, work_title) %>%
    transmute(
      label = mapply(
        build_plain_annotation_label,
        author_name,
        work_title,
        publication_year,
        author_age_at_publication
      )
    ) %>%
    pull(label)
}

build_annotation_data <- function(data, age_cutoff = 65) {
  annotation_data <- data %>%
    filter(author_age_at_publication > age_cutoff) %>%
    arrange(publication_year, author_age_at_publication, author_name, work_title)

  if (nrow(annotation_data) == 0) {
    return(annotation_data)
  }

  n_labels <- nrow(annotation_data)
  base_offset <- 0.8
  label_y <- max(data$author_age_at_publication, na.rm = TRUE) + 2.8
  label_x <- numeric(n_labels)

  display_labels <- paste0(
    vapply(annotation_data$author_name, abbreviate_author_name, character(1)),
    " (",
    as.integer(round(annotation_data$author_age_at_publication)),
    ")"
  )

  label_strings <- mapply(
    build_plotmath_label,
    annotation_data$author_name,
    annotation_data$work_title,
    annotation_data$author_age_at_publication
  )

  desired_x <- annotation_data$publication_year + base_offset
  label_x[1] <- desired_x[1]

  if (n_labels >= 2) {
    for (i in 2:n_labels) {
      year_gap <- annotation_data$publication_year[i] -
        annotation_data$publication_year[i - 1]
      text_gap <- 0.018 * (
        nchar(display_labels[i - 1]) + nchar(display_labels[i])
      )

      spacing_floor <- case_when(
        year_gap <= 1 ~ 2.8,
        year_gap <= 3 ~ 2.0,
        year_gap <= 6 ~ 1.4,
        TRUE ~ 1.1
      )

      required_gap <- min(max(spacing_floor, text_gap), 3.2)
      label_x[i] <- max(desired_x[i], label_x[i - 1] + required_gap)
    }
  }

  annotation_data %>%
    mutate(
      label = label_strings,
      label_x = label_x,
      label_y = label_y
    )
}

build_annotated_plot <- function(data, title, subtitle, caption, age_cutoff = 65) {
  annotation_data <- build_annotation_data(data, age_cutoff = age_cutoff)

  build_basic_plot(data, title, subtitle, caption, base_size = 14) +
    geom_point(
      data = annotation_data,
      aes(x = publication_year, y = author_age_at_publication),
      inherit.aes = FALSE,
      color = "#c44900",
      fill = "#f2b134",
      shape = 21,
      stroke = 0.55,
      size = 2.9
    ) +
    geom_segment(
      data = annotation_data,
      aes(
        x = publication_year,
        y = author_age_at_publication,
        xend = label_x,
        yend = label_y
      ),
      inherit.aes = FALSE,
      color = "grey55",
      linewidth = 0.35
    ) +
    geom_text(
      data = annotation_data,
      aes(x = label_x, y = label_y, label = label),
      inherit.aes = FALSE,
      parse = TRUE,
      angle = 62,
      hjust = 0,
      vjust = 0.2,
      size = 4.3,
      lineheight = 0.95,
      color = "#333333"
    ) +
    coord_cartesian(clip = "off") +
    scale_y_continuous(expand = expansion(mult = c(0.03, 0.22))) +
    theme(plot.margin = margin(12, 120, 12, 12))
}

build_highlighted_plot <- function(data, title, subtitle, caption, age_cutoff = 65) {
  highlight_data <- data %>%
    filter(author_age_at_publication > age_cutoff)

  build_basic_plot(data, title, subtitle, caption, base_size = 14) +
    geom_point(
      data = highlight_data,
      aes(x = publication_year, y = author_age_at_publication),
      inherit.aes = FALSE,
      color = "#c44900",
      fill = "#f2b134",
      shape = 21,
      stroke = 0.55,
      size = 2.9
    )
}

# Load data -----

works <- read_csv(works_path, show_col_types = FALSE)
authors <- read_csv(authors_path, show_col_types = FALSE)
canon <- read_tsv(canon_path, show_col_types = FALSE)
decade_canon <- read_tsv(
  decade_canon_path,
  show_col_types = FALSE,
  col_types = cols(
    selected_decade = col_character(),
    author_name = col_character(),
    work_title = col_character(),
    publication_year = col_integer()
  )
)

birth_years <- authors %>%
  transmute(
    author_name,
    birth_year = suppressWarnings(as.integer(birth_year))
  )

selected_major_titles <- build_selected_major_titles(canon)

# Full work table outputs -----

works_with_ages <- works %>%
  transmute(
    author_name,
    work_title,
    publication_year = suppressWarnings(as.integer(publication_year))
  ) %>%
  add_author_ages(birth_years)

if (should_render("all_plot_data")) {
  write_csv(works_with_ages, all_plot_data_path)
}

all_annotated_labels_80_plus <- build_annotation_labels(
  works_with_ages,
  age_cutoff = 80,
  inclusive = TRUE
)

if (should_render("all_annotated_labels_80_plus")) {
  write_lines(all_annotated_labels_80_plus, all_annotated_labels_80_plus_path)
}

all_works_plot <- build_basic_plot(
  works_with_ages,
  title = NULL,
  subtitle = NULL,
  caption = NULL
)

if (should_render("all_plot")) {
  ggsave(
    filename = all_plot_path,
    plot = all_works_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

major_plot_data <- build_major_plot_data(
  works_with_ages,
  selected_major_titles,
  include_small_oeuvre_fallback = TRUE
)

if (should_render("major_plot_data")) {
  write_csv(major_plot_data, major_plot_data_path)
}

major_works_plot <- build_basic_plot(
  major_plot_data,
  title = "Author Age at Publication",
  subtitle = "Subjective major works only",
  caption = paste(
    "Subjective major-work filter from authors_subjective_canon.tsv.",
    "Authors with 4 or fewer listed works default to all listed works."
  )
)

if (should_render("major_plot")) {
  ggsave(
    filename = major_plot_path,
    plot = major_works_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

major_annotated_plot <- build_annotated_plot(
  major_plot_data,
  title = NULL,
  subtitle = NULL,
  caption = NULL,
  age_cutoff = 65
)

if (should_render("major_annotated_plot")) {
  ggsave(
    filename = major_annotated_plot_path,
    plot = major_annotated_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

major_highlighted_plot <- build_highlighted_plot(
  major_plot_data,
  title = NULL,
  subtitle = NULL,
  caption = NULL,
  age_cutoff = 65
)

if (should_render("major_highlighted_plot")) {
  ggsave(
    filename = major_highlighted_plot_path,
    plot = major_highlighted_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

major_annotated_labels <- build_annotation_labels(
  major_plot_data,
  age_cutoff = 65
)

if (should_render("major_annotated_labels")) {
  write_lines(major_annotated_labels, major_annotated_labels_path)
}

major_under_30_labels <- build_labels_before_age(
  major_plot_data,
  age_cutoff = 30
)

if (should_render("major_under_30_labels")) {
  write_lines(major_under_30_labels, major_under_30_labels_path)
}

famous_novel_plot_data <- build_famous_novel_plot_data(canon, birth_years)

if (should_render("famous_plot_data")) {
  write_csv(famous_novel_plot_data, famous_plot_data_path)
}

famous_novel_plot <- build_basic_plot(
  famous_novel_plot_data,
  title = "Author Age at Publication",
  subtitle = "One subjectively chosen most famous novel per author",
  caption = paste(
    "Novel choices and publication years are manual subjective inputs from",
    "authors_subjective_canon.tsv. Non-novelists are omitted."
  )
)

if (should_render("famous_plot")) {
  ggsave(
    filename = famous_plot_path,
    plot = famous_novel_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

# Subjective decade-canon outputs -----

decade_works_with_ages <- decade_canon %>%
  transmute(
    selected_decade,
    author_name,
    work_title,
    publication_year = suppressWarnings(as.integer(publication_year))
  ) %>%
  add_author_ages(birth_years)

if (should_render("decade_all_plot_data")) {
  write_csv(decade_works_with_ages, decade_all_plot_data_path)
}

decade_all_plot <- build_basic_plot(
  decade_works_with_ages,
  title = "Author Age at Publication",
  subtitle = "Subjective decade-by-decade canon subset",
  caption = paste(
    "Manual decade-balanced selection from works_subjective_decade_canon.tsv,",
    "joined to authors_wikipedia_years_curated.csv."
  )
)

if (should_render("decade_all_plot")) {
  ggsave(
    filename = decade_all_plot_path,
    plot = decade_all_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

decade_major_plot_data <- build_major_plot_data(
  decade_works_with_ages,
  selected_major_titles,
  include_small_oeuvre_fallback = FALSE
)

if (should_render("decade_major_plot_data")) {
  write_csv(decade_major_plot_data, decade_major_plot_data_path)
}

decade_major_plot <- build_basic_plot(
  decade_major_plot_data,
  title = "Author Age at Publication",
  subtitle = "Subjective decade canon, restricted to major works",
  caption = paste(
    "Manual decade-balanced selection filtered through major_work_titles in",
    "authors_subjective_canon.tsv."
  )
)

if (should_render("decade_major_plot")) {
  ggsave(
    filename = decade_major_plot_path,
    plot = decade_major_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

decade_major_annotated_plot <- build_annotated_plot(
  decade_major_plot_data,
  title = "Author Age at Publication",
  subtitle = "Subjective decade canon major works, annotated for author age above 65",
  caption = paste(
    "Annotations mark every major-work point above age 65 in the decade-balanced",
    "canon subset."
  ),
  age_cutoff = 65
)

if (should_render("decade_major_annotated_plot")) {
  ggsave(
    filename = decade_major_annotated_plot_path,
    plot = decade_major_annotated_plot,
    width = 12,
    height = 8,
    dpi = 300
  )
}

decade_famous_plot_data <- build_famous_novel_plot_data(
  canon,
  birth_years,
  allowed_authors = unique(decade_works_with_ages$author_name)
)

if (should_render("decade_famous_plot_data")) {
  write_csv(decade_famous_plot_data, decade_famous_plot_data_path)
}

decade_famous_plot <- build_basic_plot(
  decade_famous_plot_data,
  title = "Author Age at Publication",
  subtitle = "One subjectively chosen most famous novel per author in the decade canon",
  caption = paste(
    "Most-famous-novel choices from authors_subjective_canon.tsv, limited to authors",
    "represented in works_subjective_decade_canon.tsv."
  )
)

if (should_render("decade_famous_plot")) {
  ggsave(
    filename = decade_famous_plot_path,
    plot = decade_famous_plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}
