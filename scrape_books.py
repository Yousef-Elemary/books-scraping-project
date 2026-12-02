"""Scrape every book from https://books.toscrape.com into data/books.csv.

Usage:
    python scrape_books.py                 # all ~1000 books incl. detail pages (a few minutes)
    python scrape_books.py --no-details    # listing pages only (fast)
    python scrape_books.py --max-pages 3   # quick test run
"""
from __future__ import annotations

import argparse
import logging
import re
import time
from pathlib import Path
from urllib.parse import urljoin
import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com/"
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
log = logging.getLogger("scraper")


def make_session() -> requests.Session:
    """Session with retries/backoff so one flaky response doesn't kill a long crawl."""
    s = requests.Session()
    retry = Retry(total=5, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = "books-scraping-portfolio-project/1.0"
    return s


def get_soup(session: requests.Session, url: str) -> BeautifulSoup:
    r = session.get(url, timeout=15)
    r.raise_for_status()
    r.encoding = "utf-8"  # the site omits the charset, which turns "£" into "Â£"
    return BeautifulSoup(r.text, "html.parser")


def parse_price(text: str) -> float:
    """'£51.77' (or mis-decoded 'Â£51.77') -> 51.77"""
    return float(re.sub(r"[^\d.]", "", text))


def parse_listing(soup: BeautifulSoup, page_url: str) -> list[dict]:
    """Extract one record per book card on a catalogue page."""
    books = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        rating_cls = [c for c in card.select_one("p.star-rating")["class"] if c in RATING_WORDS]
        books.append({
            "title": link["title"],
            "price": parse_price(card.select_one(".price_color").text),
            "rating": RATING_WORDS[rating_cls[0]] if rating_cls else None,
            "in_stock": "in stock" in card.select_one(".availability").text.lower(),
            "url": urljoin(page_url, link["href"]),
        })
    return books


def next_page_url(soup: BeautifulSoup, page_url: str) -> str | None:
    nxt = soup.select_one("li.next a")
    return urljoin(page_url, nxt["href"]) if nxt else None


def parse_detail(soup: BeautifulSoup) -> dict:
    """Extract category, UPC, stock count, reviews and description from a book page."""
    crumbs = [a.text.strip() for a in soup.select("ul.breadcrumb li a")]
    table = {r.th.text.strip(): r.td.text.strip() for r in soup.select("table.table-striped tr")}
    stock = re.search(r"\((\d+) available\)", table.get("Availability", ""))
    desc_header = soup.select_one("#product_description")
    desc = desc_header.find_next_sibling("p") if desc_header else None
    return {
        "category": crumbs[2] if len(crumbs) >= 3 else None,
        "upc": table.get("UPC"),
        "stock_count": int(stock.group(1)) if stock else None,
        "n_reviews": int(table["Number of reviews"]) if "Number of reviews" in table else None,
        "description": desc.text.strip() if desc else None,
    }


def scrape(max_pages: int | None, details: bool, delay: float) -> pd.DataFrame:
    session = make_session()
    url, page, books = BASE_URL, 0, []
    while url and (max_pages is None or page < max_pages):
        page += 1
        soup = get_soup(session, url)
        found = parse_listing(soup, url)
        books.extend(found)
        log.info("page %d: %d books (total %d)", page, len(found), len(books))
        url = next_page_url(soup, url)
        time.sleep(delay)

    if details:
        for i, book in enumerate(books, 1):
            try:
                book.update(parse_detail(get_soup(session, book["url"])))
            except requests.RequestException as exc:  # keep going, record the gap
                log.warning("detail failed for %s: %s", book["title"], exc)
            if i % 100 == 0:
                log.info("details: %d/%d", i, len(books))
            time.sleep(delay)
    return pd.DataFrame(books)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--no-details", action="store_true")
    ap.add_argument("--delay", type=float, default=0.2, help="seconds between requests")
    ap.add_argument("--out", default="data/books.csv")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    df = scrape(args.max_pages, not args.no_details, args.delay)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    log.info("saved %d books to %s", len(df), args.out)


if __name__ == "__main__":
    main()
