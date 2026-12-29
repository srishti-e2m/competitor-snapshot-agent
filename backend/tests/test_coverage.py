from app import agent
from app.coverage import company_label, rank_result, section_relevant
from test_agent import fake, PAGE


def test_sections_reject_pricing_as_audience_and_offer():
    pricing = "Acme uses a value-based pricing strategy and premium pricing"
    assert not section_relevant("audience", pricing, pricing)
    assert not section_relevant("offer", pricing, pricing)
    assert section_relevant("audience", "Acme serves small businesses",
                            "Our platform is designed for small businesses")


def test_company_and_official_result_ranking():
    assert company_label("https://www.starbucks.com") == "starbucks"
    official = {"url": "https://starbucks.com/menu", "title": "Coffee menu"}
    other = {"url": "https://example.com/menu", "title": "Coffee menu"}
    assert rank_result(official, "Starbucks", "offer") > rank_result(other, "Starbucks", "offer")


def test_coverage_searches_each_section_within_budget():
    claim = {"text": "Pro is $20/month", "source": PAGE["url"], "evidence": "costs 20 dollars per month"}
    client = fake(("web_search", {"query": "Acme"}),
                  ("web_search", {"query": "Acme products"}),
                  ("submit_snapshot", {"pricing": [claim]}))
    log = []
    search = lambda query: [{"url": PAGE["url"], "title": "Acme", "text": PAGE["text"]}]
    snap, *_ = agent.run_agent("Acme", client, search, lambda url: PAGE,
                               lambda *args: log.append(args), {"steps": 10, "tokens": 80000, "usd": 1})
    topics = {entry[1].get("section") for entry in log if entry[0] == "web_search"}
    assert topics >= {"offer", "pricing", "audience", "news"}
    assert len(snap["pricing"]) == 1

def test_unrelated_results_are_excluded():
    from app.coverage import matches_company
    assert matches_company({"url": "https://fleursonsunday.com/products/a", "title": "Fleurs On Sunday"}, "Fleurs On Sunday")
    assert not matches_company({"url": "https://example.com/sunday", "title": "Sunday Deliveries"}, "Fleurs On Sunday")


def test_research_navigation_links():
    from app.tools import research_links
    html = '<a href="/menu">Menu</a><a href="/about">About</a><a href="https://other.com/menu">Other</a>'
    assert [x["url"] for x in research_links(html, "https://example.com")] == [
        "https://example.com/menu", "https://example.com/about"]

def test_price_check_ignores_coffee_and_shipping():
    assert not section_relevant("pricing", "Starbucks Coffee Company", "Starbucks Coffee Company")
    assert not section_relevant("pricing", "Free shipping on orders", "Free shipping on orders")
    assert section_relevant("pricing", "A drink costs $5", "A drink costs $5")


def test_extractive_fallback_uses_source_words():
    from app.coverage import extractive_candidate
    url = "https://fleursonsunday.com"
    title = "Fleurs On Sunday - Cute Bookmarks, Greeting Cards, Stickers & More"
    result = extractive_candidate("offer", {url: title + " Shop"}, "Fleurs On Sunday", {url: title})
    assert result["text"] == result["evidence"] == title

def test_month_dated_news_and_official_news_ranking():
    from datetime import date
    assert agent.recent_date("March 2026 Reimagined rewards", date(2026, 12, 29))
    assert not agent.recent_date("January 2025 Launch", date(2026, 12, 29))
    official = {"url": "https://about.starbucks.com/news/launch", "title": "Starbucks launches 2026"}
    other = {"url": "https://example.com/starbucks-news", "title": "Starbucks news"}
    assert rank_result(official, "Starbucks", "news") > rank_result(other, "Starbucks", "news")

def test_product_price_fallback_keeps_product_and_amount_together():
    from app.coverage import extractive_candidate
    url = "https://acme.com/products/notepad"
    title = "Acme Blue Notepad"
    result = extractive_candidate("pricing", {url: "Acme Blue Notepad Regular price £7.99 GBP"},
                                  "Acme", {url: title})
    assert result["text"] == "Acme Blue Notepad costs £7.99."
    assert "£7.99" in result["evidence"]

def test_model_quota_uses_bounded_source_fallback():
    from types import SimpleNamespace
    def unavailable(**kwargs):
        raise RuntimeError("429 RESOURCE_EXHAUSTED")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    page = {"url": "https://acme.com", "title": "Acme - Coffee, Tea & Food",
            "text": "Acme - Coffee, Tea & Food"}
    log = []
    snap, tin, tout = agent.run_agent("Acme", client, lambda q: [],
        lambda url: page, lambda *args: log.append(args),
        {"steps": 10, "tokens": 80000, "usd": 1})
    assert tin == tout == 0
    assert snap["offer"][0]["source"] == page["url"]
    assert "quota" in snap["gaps"][0].lower()
    assert sum(x[0] in ("web_search", "fetch_page") for x in log) <= 10

def test_transient_model_error_uses_source_fallback():
    from types import SimpleNamespace
    def unavailable(**kwargs):
        raise RuntimeError("503 service unavailable")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    page = {"url": "https://acme.com", "title": "Acme - Coffee, Tea & Food",
            "text": "Acme - Coffee, Tea & Food"}
    snap, *_ = agent.run_agent("Acme", client, lambda q: [], lambda url: page,
                              lambda *args: None, {"steps": 10, "tokens": 80000, "usd": 1})
    assert snap["offer"]
    assert "temporarily unavailable" in snap["gaps"][0]

def test_news_fallback_skips_outdated_timeline_entries(monkeypatch):
    from datetime import date
    import app.coverage as coverage
    from app.coverage import extractive_candidate
    from app.agent import recent_date
    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 29)
    monkeypatch.setattr(coverage, "date", FixedDate)
    year = 2026
    url = "https://acme.com/news/timeline"
    text = f"JANUARY {year - 2} Old launch of coffee. MARCH {year} Launched a new coffee menu for customers."
    result = extractive_candidate("news", {url: text}, "Acme", {url: "Acme timeline"})
    assert result and str(year) in result["evidence"]
    assert recent_date(result["evidence"], date(2026, 12, 29))
