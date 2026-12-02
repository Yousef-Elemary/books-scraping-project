# 📚 Books to Scrape: Web Scraping & Analysis

An end-to-end project: a robust scraper collects all **1,000 books** from [books.toscrape.com](https://books.toscrape.com), and a notebook cleans the data and analyses prices, ratings, categories and stock.

> books.toscrape.com is a practice site with fictional data, so this project demonstrates **method** (scraping, cleaning, honest statistics), not real publishing insight.

## What it does
- **Scrapes the whole catalogue** by following pagination (the first version scraped only page 1, 20 books) and visits each book page for category, UPC, stock count, review count and description.
- **Robust by design:** automatic retries with backoff, a polite delay between requests, a fixed `£` encoding bug, and failed pages logged instead of crashing the crawl.
- **Tested parsers:** parsing logic is separate from networking and covered by offline tests (`pytest`).
- **Typed, validated data:** prices as numbers, ratings as 1–5 integers, with checks for duplicates (UPC is the unique key), missing values and price range.
- **Analysis:** price and rating distributions, price vs rating (Spearman correlation + box plot), category comparison with a minimum-size filter, stock overview. The final summary cell generates its numbers from the data.

## Repository structure
```
├── scrape_books.py          # the crawler (CLI)
├── books_analysis.ipynb     # cleaning + analysis
├── tests/test_parsers.py    # offline parser tests
├── data/books.csv           # created by the scraper
├── images/                  # charts exported by the notebook
├── requirements.txt
└── README.md
```

## Run it
```bash
pip install -r requirements.txt
python scrape_books.py              # full crawl with detail pages (a few minutes)
python scrape_books.py --max-pages 3 --no-details   # quick test
pytest tests                        # parser tests
jupyter notebook books_analysis.ipynb
```

## Tech stack
Python · requests · BeautifulSoup · pandas · Matplotlib · Seaborn

## Scraping etiquette
The target site is intentionally open for scraping practice. The crawler identifies itself, sleeps between requests and retries gently. Check a site's terms and `robots.txt` before scraping any real one.
