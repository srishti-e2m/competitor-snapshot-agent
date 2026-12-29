from types import SimpleNamespace

from app import agent
from app.coverage import audience_candidates, matches_company, section_relevant


def test_short_brand_and_explicit_customer_statement():
    url = "https://www.e2msolutions.com/about-e2m/"
    text = "E2M exists to help digital agencies grow faster."
    assert matches_company({"url": url, "title": "About E2M"}, "E2M")
    candidates = audience_candidates({url: text}, "E2M", {url: "About E2M"})
    assert candidates[0]["evidence"] == text
    assert section_relevant("audience", text, text)


def test_event_headline_is_not_company_audience():
    title = "The AI Event Built For Agencies: E2M's Vistara Hits Austin"
    assert not section_relevant("audience", title, title)


def test_e2m_audience_from_fetched_page():
    def unavailable(**kwargs):
        raise RuntimeError("503 service unavailable")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    url = "https://www.e2msolutions.com"
    text = "E2M exists to help digital agencies grow faster."
    page = {"url": url, "title": "E2M white label partner", "text": text}
    snap, *_ = agent.run_agent(url, client, lambda _: [], lambda _: page, lambda *args: None,
                              {"steps": 10, "tokens": 80000, "usd": 1})
    assert snap["audience"][0]["source"] == url
    assert "digital agencies" in snap["audience"][0]["text"]


def test_model_timeout_uses_available_evidence():
    import httpx
    def unavailable(**kwargs):
        raise httpx.ReadTimeout("timed out")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    url = "https://acme.com"
    page = {"url": url, "title": "Acme", "text": "Acme offers coffee and tea products."}
    snap, *_ = agent.run_agent("Acme", client, lambda _: [], lambda _: page, lambda *args: None,
                              {"steps": 10, "tokens": 80000, "usd": 1})
    assert snap["offer"]
    assert "temporarily unavailable" in snap["gaps"][0]


def test_model_transport_timeout_from_other_http_client():
    class ReadTimeout(Exception):
        pass
    def unavailable(**kwargs):
        raise ReadTimeout("timed out")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    url = "https://acme.com"
    page = {"url": url, "title": "Acme", "text": "Acme offers coffee and tea products."}
    snap, *_ = agent.run_agent("Acme", client, lambda _: [], lambda _: page, lambda *args: None,
                              {"steps": 10, "tokens": 80000, "usd": 1})
    assert snap["offer"]
