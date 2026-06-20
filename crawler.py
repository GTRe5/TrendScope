"""
crawler.py
==========
A small, well-documented web crawler for GitHub's public "Trending"
page (https://github.com/trending).

Why this data source?
----------------------
* It's real, live data -- the ranking changes throughout the day.
* It's a public page, so no API key, OAuth token, or rate-limit
  headache is needed for a small demo like this one.
* We only ever fetch ONE page per call, which is polite/low-volume.

If you outgrow this, GitHub also has an official REST/GraphQL API
(https://docs.github.com/en/rest) that's a better fit for production
or high-volume use.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

import pandas as pd
import requests
from bs4 import BeautifulSoup

TRENDING_URL = "https://github.com/trending"
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ColabCrawlerDemo/1.0)"}
VALID_PERIODS = {"daily", "weekly", "monthly"}


def crawl_github_trending(language: str = "", since: str = "daily") -> pd.DataFrame:
    """
    Crawl GitHub's trending-repositories page and return a tidy DataFrame.

    Parameters
    ----------
    language : str, optional
        Restrict results to one language, e.g. "python", "rust".
        Leave empty ("") for all languages.
    since : {"daily", "weekly", "monthly"}
        Trending window, matching GitHub's own filter options.

    Returns
    -------
    pandas.DataFrame
        One row per trending repository, columns:
        rank, owner, name, full_name, description, language,
        stars, forks, stars_gained, since, url, crawled_at
    """
    if since not in VALID_PERIODS:
        raise ValueError(f"`since` must be one of {VALID_PERIODS}, got {since!r}")

    params = {"since": since}
    if language:
        params["language"] = language

    response = requests.get(TRENDING_URL, headers=REQUEST_HEADERS, params=params, timeout=15)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    crawled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [
        _parse_repo_card(article, rank=rank, since=since, crawled_at=crawled_at)
        for rank, article in enumerate(soup.select("article.Box-row"), start=1)
    ]
    return pd.DataFrame(rows)


def _parse_repo_card(article, *, rank: int, since: str, crawled_at: str) -> dict:
    """Extract one repository's fields from its <article class="Box-row"> tag."""
    title_link = article.select_one("h2.lh-condensed a")
    href = title_link["href"].strip("/") if title_link else ""
    owner, _, name = href.partition("/")

    description_tag = article.select_one("p.col-9")
    star_tag = article.select_one('a[href$="/stargazers"]')
    fork_tag = article.select_one('a[href$="/forks"]')
    language_tag = article.select_one('span[itemprop="programmingLanguage"]')
    period_tag = article.select_one("span.float-sm-right")

    stars_gained = 0
    if period_tag:
        match = re.search(r"([\d,]+)", period_tag.text)
        if match:
            stars_gained = int(match.group(1).replace(",", ""))

    return {
        "rank": rank,
        "owner": owner,
        "name": name,
        "full_name": f"{owner}/{name}" if owner else name,
        "description": description_tag.text.strip() if description_tag else "",
        "language": language_tag.text.strip() if language_tag else "Unknown",
        "stars": _to_int(star_tag.text) if star_tag else 0,
        "forks": _to_int(fork_tag.text) if fork_tag else 0,
        "stars_gained": stars_gained,
        "since": since,
        "url": f"https://github.com/{owner}/{name}" if owner else "",
        "crawled_at": crawled_at,
    }


def _to_int(text: str) -> int:
    """Turn '1,234' -> 1234 (handles GitHub's comma-formatted numbers)."""
    return int(text.strip().replace(",", "") or 0)


if __name__ == "__main__":
    # Quick manual test: `python crawler.py`
    data = crawl_github_trending()
    print(f"Crawled {len(data)} trending repositories.")
    print(data[["full_name", "language", "stars", "stars_gained"]].head(10))
