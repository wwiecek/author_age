#!/usr/bin/env python3
"""Merge online-derived author works with a manual knowledge-based supplement.

The raw online export stays untouched. This script builds a curated author-level
CSV with separate columns for the online list, manual additions, and combined
works.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = ROOT / "authors_wikipedia_years.csv"
MANUAL_FILE = ROOT / "authors_manual_major_works.tsv"
OUTPUT_FILE = ROOT / "authors_wikipedia_years_curated.csv"

YEAR_SUFFIX_RE = re.compile(r"\s+\((\d{4})\)$")


def split_works(text: str) -> list[str]:
    return [part.strip() for part in text.split("|") if part.strip()]


def normalize_work_title(text: str) -> str:
    text = YEAR_SUFFIX_RE.sub("", text.strip())
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def load_manual_works(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        return {
            row["author_name"]: row["major_fiction_works_added_by_knowledge"].strip()
            for row in reader
        }


def join_works(works: list[str]) -> str:
    return " | ".join(works)


def is_duplicate_title(candidate: str, existing_titles: set[str]) -> bool:
    for existing in existing_titles:
        if candidate == existing:
            return True

        shorter, longer = sorted([candidate, existing], key=len)
        if len(shorter.split()) >= 2 and f" {shorter} " in f" {longer} ":
            return True

    return False


def build_curated_rows() -> list[dict[str, str]]:
    manual_map = load_manual_works(MANUAL_FILE)

    with SOURCE_FILE.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    source_authors = [row["author_name"] for row in rows]
    manual_authors = list(manual_map)
    if source_authors != manual_authors:
        raise ValueError(
            "Manual supplement author order does not match authors_wikipedia_years.csv"
        )

    curated_rows: list[dict[str, str]] = []
    for row in rows:
        online_works = split_works(row["major_fiction_works"])
        added_works = split_works(manual_map[row["author_name"]])

        seen = {normalize_work_title(work) for work in online_works}
        deduped_added: list[str] = []
        for work in added_works:
            key = normalize_work_title(work)
            if key and not is_duplicate_title(key, seen):
                deduped_added.append(work)
                seen.add(key)

        curated_works = online_works + deduped_added
        row["major_fiction_works_added_by_knowledge"] = join_works(deduped_added)
        row["major_fiction_works_count_added_by_knowledge"] = str(len(deduped_added))
        row["major_fiction_works_curated"] = join_works(curated_works)
        row["major_fiction_works_count_curated"] = str(len(curated_works))
        curated_rows.append(row)

    return curated_rows


def main() -> None:
    rows = build_curated_rows()
    fieldnames = list(rows[0].keys())
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
