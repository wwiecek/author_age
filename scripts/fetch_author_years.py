#!/usr/bin/env python3
"""Resolve author metadata and major fiction works from Wikipedia/Wikidata.

Input:
  - authors_by_decade.txt in the project root

Outputs:
  - authors_unique.txt
  - authors_wikipedia_years.csv
  - author_major_fiction_works.csv

Method:
  - Resolve each author to an English Wikipedia page and Wikidata item.
  - Pull birth and death dates from Wikidata.
  - Query Wikidata for works with an English Wikipedia article and keep only
    entries that look like fiction based on the English article description and
    instance labels.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECADE_FILE = ROOT / "authors_by_decade.txt"
UNIQUE_FILE = ROOT / "authors_unique.txt"
AUTHOR_CSV_FILE = ROOT / "authors_wikipedia_years.csv"
WORKS_CSV_FILE = ROOT / "author_major_fiction_works.csv"
CACHE_DIR = ROOT / ".cache"
AUTHOR_CACHE_FILE = CACHE_DIR / "wikipedia_author_cache.json"
WORKS_CACHE_FILE = CACHE_DIR / "wikipedia_author_works_cache.json"
WORK_PAGE_CACHE_FILE = CACHE_DIR / "wikipedia_work_page_cache.json"

USER_AGENT = "author-age-repo/0.2 (scripted Wikipedia/Wikidata resolver)"

TITLE_OVERRIDES = {
    "Madame de Stael": "Germaine de Stael",
    "Francois-Rene de Chateaubriand": "Francois-Rene de Chateaubriand",
    "William Beckford": "William Thomas Beckford",
    "Honore de Balzac": "Honore de Balzac",
    "Charlotte Bronte": "Charlotte Bronte",
    "Emily Bronte": "Emily Bronte",
    "Anne Bronte": "Anne Bronte",
    "Matthew Lewis": "Matthew Gregory Lewis",
    "John Galt": "John Galt (novelist)",
    "Emile Zola": "Emile Zola",
    "Benito Perez Galdos": "Benito Perez Galdos",
    "Gabriel Garcia Marquez": "Gabriel Garcia Marquez",
    "Gunter Grass": "Gunter Grass",
    "Julio Cortazar": "Julio Cortazar",
    "Jose Saramago": "Jose Saramago",
    "Herta Muller": "Herta Muller",
    "David Mitchell": "David Mitchell (author)",
    "J. M. G. Le Clezio": "J. M. G. Le Clezio",
    "J. M. Coetzee": "J. M. Coetzee",
    "Colm Toibin": "Colm Toibin",
    "Andre Gide": "Andre Gide",
}

FICTION_INCLUDE_KEYWORDS = {
    "novel",
    "novella",
    "short story",
    "story collection",
    "play",
    "drama",
    "tragedy",
    "comedy",
    "fiction",
    "fictional",
    "fairy tale",
    "children's book",
    "children's novel",
    "dramatico-musical work",
}

FICTION_EXCLUDE_KEYWORDS = {
    "essay",
    "memoir",
    "autobiograph",
    "biograph",
    "letter",
    "diary",
    "speech",
    "lecture",
    "criticism",
    "history",
    "travel",
    "philosoph",
    "treatise",
    "manual",
    "encyclopedia",
    "non-fiction",
    "poetry",
    "poem",
    "ballad",
    "series",
    "trilogy",
    "tetralogy",
    "dilogy",
    "cycle",
}

NONFICTION_TITLE_PATTERNS = [
    r"^lives? of\b",
    r"^memoirs?\b",
    r"^essays?\b",
    r"^letters\b",
    r"^travels?\b",
    r"^journals?\b",
]


def http_json(
    url: str,
    extra_headers: dict | None = None,
    backoff_seconds: list[int] | None = None,
) -> dict:
    if backoff_seconds is None:
        backoff_seconds = [1, 3, 6, 12, 20]
    last_error: Exception | None = None
    for attempt, delay in enumerate(backoff_seconds, start=1):
        headers = {"User-Agent": USER_AGENT}
        if extra_headers:
            headers.update(extra_headers)
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in {429, 500, 502, 503, 504}:
                raise
        except urllib.error.URLError as exc:
            last_error = exc
        if attempt < len(backoff_seconds):
            time.sleep(delay)
    assert last_error is not None
    raise last_error


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def load_cache(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_cache(path: Path, cache: dict) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    path.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def parse_unique_authors(path: Path) -> list[str]:
    authors: list[str] = []
    seen: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("- "):
            continue
        name = line[2:].strip()
        if name and name not in seen:
            authors.append(name)
            seen.add(name)
    return authors


def query_title_page(title: str) -> dict | None:
    encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = (
        "https://en.wikipedia.org/w/api.php"
        "?action=query&format=json&redirects=1&prop=pageprops|description"
        f"&titles={encoded}"
    )
    data = http_json(url)
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        if "missing" in page:
            return None
        return page
    return None


def query_page_description(article_url: str, fallback_title: str) -> str:
    title = fallback_title
    if "/wiki/" in article_url:
        title = urllib.parse.unquote(article_url.split("/wiki/", 1)[1])
        title = title.replace("_", " ")
    summary_title = urllib.parse.quote(title.replace(" ", "_"), safe="")
    summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{summary_title}"
    try:
        data = http_json(summary_url, backoff_seconds=[0])
        description = data.get("description", "")
        if description:
            return description
    except Exception:
        pass

    encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = (
        "https://en.wikipedia.org/w/api.php"
        "?action=query&format=json&redirects=1&prop=description"
        f"&titles={encoded}"
    )
    try:
        data = http_json(url, backoff_seconds=[0])
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            if "missing" in page:
                return ""
            return page.get("description", "")
    except Exception:
        return ""
    return ""


def search_pages(name: str) -> list[dict]:
    encoded = urllib.parse.quote(name, safe="")
    url = (
        "https://en.wikipedia.org/w/api.php"
        "?action=query&format=json&list=search&srlimit=5&srprop="
        f"&srsearch={encoded}"
    )
    return http_json(url).get("query", {}).get("search", [])


def extract_claim_time(entity: dict, prop: str) -> str:
    claims = entity.get("claims", {}).get(prop, [])
    if not claims:
        return ""
    mainsnak = claims[0].get("mainsnak", {})
    datavalue = mainsnak.get("datavalue", {})
    value = datavalue.get("value", {})
    return value.get("time", "")


def extract_year(time_value: str) -> str:
    if not time_value:
        return ""
    match = re.match(r"^[+-](\d{1,16})-", time_value)
    if not match:
        return ""
    year = str(int(match.group(1)))
    if time_value.startswith("-"):
        return f"-{year}"
    return year


def extract_iso_year(time_value: str) -> str:
    if not time_value:
        return ""
    match = re.match(r"^(-?\d{1,16})", time_value)
    if not match:
        return ""
    return str(int(match.group(1)))


def instance_is_human(entity: dict) -> bool:
    for claim in entity.get("claims", {}).get("P31", []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value", {})
        if value.get("id") == "Q5":
            return True
    return False


def get_wikidata_entity(qid: str) -> dict:
    url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
    data = http_json(url)
    return data["entities"][qid]


def resolve_author(name: str) -> dict:
    query_name = TITLE_OVERRIDES.get(name, name)
    page = query_title_page(query_name)
    method = "title"
    if page is None:
        for result in search_pages(name):
            candidate_title = result.get("title", "")
            page = query_title_page(candidate_title)
            if page is not None:
                method = "search"
                break
    if page is None:
        raise RuntimeError(f"Could not resolve Wikipedia page for {name}")

    title = page.get("title", "")
    qid = page.get("pageprops", {}).get("wikibase_item", "")
    description = page.get("description", "")
    if not qid:
        raise RuntimeError(f"No Wikidata item found for {name} ({title})")

    entity = get_wikidata_entity(qid)
    birth_date = extract_claim_time(entity, "P569")
    death_date = extract_claim_time(entity, "P570")
    birth_year = extract_year(birth_date)
    death_year = extract_year(death_date)
    human = instance_is_human(entity)

    confidence = "medium"
    if method == "title" and human:
        confidence = "high"
    if normalize(name) == normalize(title) and human:
        confidence = "high"
    if not birth_year:
        confidence = "low"

    return {
        "author_name": name,
        "wikipedia_title": title,
        "wikidata_id": qid,
        "birth_date": birth_date,
        "birth_year": birth_year,
        "death_date": death_date,
        "death_year": death_year,
        "lookup_method": method,
        "wikipedia_description": description,
        "is_human": str(human).lower(),
        "confidence": confidence,
        "source_url": (
            "https://en.wikipedia.org/wiki/"
            f"{urllib.parse.quote(title.replace(' ', '_'))}"
        ),
    }


def query_major_works_batch(author_qids: list[str]) -> dict[str, list[dict]]:
    author_values = " ".join(f"wd:{qid}" for qid in author_qids)
    query = f"""
    SELECT ?work ?workLabel ?article ?articleDescription ?publicationDate
           ?instanceLabel ?genreLabel ?author
    WHERE {{
      VALUES ?author {{ {author_values} }}
      ?work wdt:P50 ?author .
      ?article schema:about ?work ;
               schema:isPartOf <https://en.wikipedia.org/> .
      OPTIONAL {{
        ?article schema:description ?articleDescription .
        FILTER(LANG(?articleDescription) = "en")
      }}
      OPTIONAL {{ ?work wdt:P577 ?publicationDate . }}
      OPTIONAL {{
        ?work wdt:P31 ?instance .
        ?instance rdfs:label ?instanceLabel .
        FILTER(LANG(?instanceLabel) = "en")
      }}
      OPTIONAL {{
        ?work wdt:P136 ?genre .
        ?genre rdfs:label ?genreLabel .
        FILTER(LANG(?genreLabel) = "en")
      }}
      SERVICE wikibase:label {{
        bd:serviceParam wikibase:language "en" .
      }}
    }}
    """
    encoded = urllib.parse.quote(query, safe="")
    url = f"https://query.wikidata.org/sparql?format=json&query={encoded}"
    data = http_json(
        url,
        extra_headers={"Accept": "application/sparql-results+json"},
    )
    grouped: dict[str, list[dict]] = {qid: [] for qid in author_qids}
    for binding in data.get("results", {}).get("bindings", []):
        author_uri = binding.get("author", {}).get("value", "")
        author_qid = author_uri.rsplit("/", 1)[-1]
        grouped.setdefault(author_qid, []).append(binding)
    return grouped


def looks_like_fiction(
    title: str,
    description: str,
    instance_labels: set[str],
    genre_labels: set[str],
) -> bool:
    title_text = title.lower()
    if any(re.search(pattern, title_text) for pattern in NONFICTION_TITLE_PATTERNS):
        return False
    text = " ".join(
        [description, *sorted(instance_labels), *sorted(genre_labels)]
    ).lower()
    if any(keyword in text for keyword in FICTION_EXCLUDE_KEYWORDS):
        return False
    if any(keyword in text for keyword in FICTION_INCLUDE_KEYWORDS):
        return True
    if "book by" in description.lower() and "literary work" in instance_labels:
        return True
    return False


def needs_page_description(description: str, instance_labels: set[str], genre_labels: set[str]) -> bool:
    if description.strip():
        return False
    if genre_labels:
        return False
    informative_instances = {
        label for label in instance_labels
        if label not in {"literary work", "written work"}
    }
    return not informative_instances


def plausible_publication_year(author_row: dict, publication_year: str) -> bool:
    if not publication_year:
        return True
    try:
        year = int(publication_year)
    except ValueError:
        return False
    birth_year = author_row.get("birth_year", "")
    death_year = author_row.get("death_year", "")
    if birth_year:
        if year < int(birth_year) - 1:
            return False
    if death_year:
        if year > int(death_year) + 10:
            return False
    return True


def bindings_to_author_works(
    author_row: dict,
    bindings: list[dict],
    work_page_cache: dict,
) -> list[dict]:
    grouped: dict[str, dict] = {}

    for binding in bindings:
        work_uri = binding["work"]["value"]
        work_id = work_uri.rsplit("/", 1)[-1]
        title = binding.get("workLabel", {}).get("value", "")
        article_url = binding.get("article", {}).get("value", "")
        description = binding.get("articleDescription", {}).get("value", "")
        publication_date = binding.get("publicationDate", {}).get("value", "")
        publication_year = extract_iso_year(publication_date)
        instance_label = binding.get("instanceLabel", {}).get("value", "")
        genre_label = binding.get("genreLabel", {}).get("value", "")

        row = grouped.setdefault(
            work_id,
            {
                "author_name": author_row["author_name"],
                "author_qid": author_row["wikidata_id"],
                "work_qid": work_id,
                "work_title": title,
                "publication_date": publication_date,
                "publication_year": publication_year,
                "wikipedia_description": description,
                "instance_labels": set(),
                "genre_labels": set(),
                "work_url": article_url,
            },
        )
        if publication_date and not row["publication_date"]:
            row["publication_date"] = publication_date
        if publication_year and not row["publication_year"]:
            row["publication_year"] = publication_year
        if description and not row["wikipedia_description"]:
            row["wikipedia_description"] = description
        if title and not row["work_title"]:
            row["work_title"] = title
        if article_url and not row["work_url"]:
            row["work_url"] = article_url
        if instance_label:
            row["instance_labels"].add(instance_label)
        if genre_label:
            row["genre_labels"].add(genre_label)

    works = []
    for row in grouped.values():
        instance_labels = row["instance_labels"]
        genre_labels = row["genre_labels"]
        work_title = row["work_title"]
        work_url = row["work_url"]
        page_description = ""
        if needs_page_description(
            row["wikipedia_description"],
            instance_labels,
            genre_labels,
        ):
            cache_key = work_url or work_title
            if cache_key in work_page_cache:
                page_description = work_page_cache[cache_key]
            else:
                page_description = query_page_description(work_url, work_title)
                work_page_cache[cache_key] = page_description
                save_cache(WORK_PAGE_CACHE_FILE, work_page_cache)
                time.sleep(0.2)

        effective_description = row["wikipedia_description"] or page_description
        if not looks_like_fiction(
            work_title,
            effective_description,
            instance_labels,
            genre_labels,
        ):
            continue
        if not plausible_publication_year(author_row, row["publication_year"]):
            continue
        works.append(
            {
                "author_name": row["author_name"],
                "author_qid": row["author_qid"],
                "work_qid": row["work_qid"],
                "work_title": row["work_title"],
                "publication_date": row["publication_date"],
                "publication_year": row["publication_year"],
                "instance_labels": " | ".join(sorted(instance_labels)),
                "genre_labels": " | ".join(sorted(genre_labels)),
                "wikipedia_description": effective_description,
                "work_url": row["work_url"],
            }
        )

    works.sort(
        key=lambda row: (
            row["publication_year"] == "",
            int(row["publication_year"]) if row["publication_year"] else 999999,
            row["work_title"],
        )
    )

    if works:
        for work in works:
            work["is_first_major_fiction_work"] = "false"
            work["is_last_major_fiction_work"] = "false"
        works[0]["is_first_major_fiction_work"] = "true"
        works[-1]["is_last_major_fiction_work"] = "true"
    return works


def author_works(author_row: dict, work_page_cache: dict) -> list[dict]:
    bindings = query_major_works_batch([author_row["wikidata_id"]])
    return bindings_to_author_works(
        author_row,
        bindings.get(author_row["wikidata_id"], []),
        work_page_cache,
    )


def summarize_works(works: list[dict]) -> dict:
    if not works:
        return {
            "major_fiction_works_count": "0",
            "first_major_fiction_work": "",
            "first_major_fiction_year": "",
            "last_major_fiction_work": "",
            "last_major_fiction_year": "",
            "major_fiction_works": "",
        }

    dated_works = [work for work in works if work["publication_year"]]
    ordered = dated_works or works
    first = ordered[0]
    last = ordered[-1]
    work_list = []
    for work in works:
        label = work["work_title"]
        if work["publication_year"]:
            label = f"{label} ({work['publication_year']})"
        work_list.append(label)

    return {
        "major_fiction_works_count": str(len(works)),
        "first_major_fiction_work": first["work_title"],
        "first_major_fiction_year": first["publication_year"],
        "last_major_fiction_work": last["work_title"],
        "last_major_fiction_year": last["publication_year"],
        "major_fiction_works": " | ".join(work_list),
    }


def write_unique_file(authors: list[str]) -> None:
    UNIQUE_FILE.write_text("\n".join(authors) + "\n", encoding="utf-8")


def write_author_csv(rows: list[dict]) -> None:
    fieldnames = [
        "author_name",
        "wikipedia_title",
        "wikidata_id",
        "birth_date",
        "birth_year",
        "death_date",
        "death_year",
        "lookup_method",
        "wikipedia_description",
        "is_human",
        "confidence",
        "major_fiction_works_count",
        "first_major_fiction_work",
        "first_major_fiction_year",
        "last_major_fiction_work",
        "last_major_fiction_year",
        "major_fiction_works",
        "source_url",
    ]
    with AUTHOR_CSV_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_works_csv(rows: list[dict]) -> None:
    fieldnames = [
        "author_name",
        "author_qid",
        "work_qid",
        "work_title",
        "publication_date",
        "publication_year",
        "instance_labels",
        "genre_labels",
        "wikipedia_description",
        "is_first_major_fiction_work",
        "is_last_major_fiction_work",
        "work_url",
    ]
    with WORKS_CSV_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    authors = parse_unique_authors(DECADE_FILE)
    write_unique_file(authors)

    author_cache = load_cache(AUTHOR_CACHE_FILE)
    works_cache = load_cache(WORKS_CACHE_FILE)
    work_page_cache = load_cache(WORK_PAGE_CACHE_FILE)
    ordered_author_rows: list[dict] = []

    for author in authors:
        if author in author_cache:
            author_row = author_cache[author]
        else:
            author_row = resolve_author(author)
            author_cache[author] = author_row
            save_cache(AUTHOR_CACHE_FILE, author_cache)
            time.sleep(0.35)
        ordered_author_rows.append(author_row)

    uncached = [row for row in ordered_author_rows if row["author_name"] not in works_cache]
    batch_size = 1
    processed = len(ordered_author_rows) - len(uncached)

    for batch_start in range(0, len(uncached), batch_size):
        batch = uncached[batch_start : batch_start + batch_size]
        qids = [row["wikidata_id"] for row in batch]
        batch_bindings = query_major_works_batch(qids)
        for author_row in batch:
            works = bindings_to_author_works(
                author_row,
                batch_bindings.get(author_row["wikidata_id"], []),
                work_page_cache,
            )
            works_cache[author_row["author_name"]] = works
            save_cache(WORKS_CACHE_FILE, works_cache)
            save_cache(WORK_PAGE_CACHE_FILE, work_page_cache)
            processed += 1
            summary = summarize_works(works)
            print(
                f"[{processed:03d}/{len(authors):03d}] {author_row['author_name']} -> "
                f"{author_row['wikipedia_title']} ({author_row['birth_year']}-"
                f"{author_row['death_year']}) works={summary['major_fiction_works_count']}",
                file=sys.stderr,
            )
        time.sleep(1.0)

    author_rows: list[dict] = []
    work_rows: list[dict] = []
    for i, author_row in enumerate(ordered_author_rows, start=1):
        works = works_cache[author_row["author_name"]]
        summary = summarize_works(works)
        author_rows.append({**author_row, **summary})
        work_rows.extend(works)

    write_author_csv(author_rows)
    write_works_csv(work_rows)
    save_cache(AUTHOR_CACHE_FILE, author_cache)
    save_cache(WORKS_CACHE_FILE, works_cache)
    save_cache(WORK_PAGE_CACHE_FILE, work_page_cache)

    low_confidence = [row["author_name"] for row in author_rows if row["confidence"] != "high"]
    no_works = [row["author_name"] for row in author_rows if row["major_fiction_works_count"] == "0"]
    if low_confidence:
        print("\nLow-confidence author rows: " + ", ".join(low_confidence), file=sys.stderr)
    if no_works:
        print("\nAuthors with zero captured works: " + ", ".join(no_works), file=sys.stderr)
    print(
        f"\nWrote {UNIQUE_FILE.name}, {AUTHOR_CSV_FILE.name}, and "
        f"{WORKS_CSV_FILE.name}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
