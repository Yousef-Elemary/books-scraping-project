"""Offline tests: parsers run against small HTML fixtures (no network needed)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bs4 import BeautifulSoup
from scrape_books import parse_listing, parse_detail, next_page_url, parse_price

LISTING = """
<ol class="row"><li><article class="product_pod">
  <p class="star-rating Three"></p>
  <h3><a href="catalogue/a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
  <div class="product_price"><p class="price_color">Â£51.77</p>
  <p class="instock availability"><i class="icon-ok"></i> In stock</p></div>
</article></li></ol>
<ul class="pager"><li class="next"><a href="catalogue/page-2.html">next</a></li></ul>"""

DETAIL = """
<ul class="breadcrumb"><li><a>Home</a></li><li><a>Books</a></li><li><a>Poetry</a></li><li class="active">A Light</li></ul>
<div id="product_description" class="sub-header"><h2>Product Description</h2></div>
<p>It's more than a collection of poems.</p>
<table class="table table-striped">
 <tr><th>UPC</th><td>a897fe39b1053632</td></tr>
 <tr><th>Availability</th><td>In stock (22 available)</td></tr>
 <tr><th>Number of reviews</th><td>0</td></tr>
</table>"""

def test_price_handles_misdecoded_pound():
    assert parse_price("Â£51.77") == 51.77 and parse_price("£5.00") == 5.0

def test_listing():
    soup = BeautifulSoup(LISTING, "html.parser")
    (book,) = parse_listing(soup, "https://books.toscrape.com/")
    assert book["title"] == "A Light in the Attic"
    assert book["price"] == 51.77 and book["rating"] == 3 and book["in_stock"] is True
    assert book["url"] == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    assert next_page_url(soup, "https://books.toscrape.com/") == "https://books.toscrape.com/catalogue/page-2.html"

def test_detail():
    d = parse_detail(BeautifulSoup(DETAIL, "html.parser"))
    assert d == {"category": "Poetry", "upc": "a897fe39b1053632", "stock_count": 22,
                 "n_reviews": 0, "description": "It's more than a collection of poems."}

if __name__ == "__main__":
    test_price_handles_misdecoded_pound(); test_listing(); test_detail(); print("all parser tests passed")
