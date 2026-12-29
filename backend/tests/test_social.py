from types import SimpleNamespace

from app import agent
from app.social import linked_profiles, matches_post, profile


def test_only_linked_public_profiles_are_identified():
    html = '''<a href="https://www.linkedin.com/company/acme/">LinkedIn</a>
    <a href="https://x.com/acme">X</a><a href="https://x.com/intent/tweet">Share</a>
    <a href="https://www.instagram.com/p/123">Post</a>'''
    profiles = linked_profiles(html=html)
    assert [p["platform"] for p in profiles] == ["LinkedIn", "X"]
    assert profile("ftp://x.com/acme") is None
    assert matches_post("https://x.com/acme/status/123", profiles[1])
    assert not matches_post("https://x.com/another/status/123", profiles[1])


def test_unlinked_social_posts_cannot_support_core_claims():
    url = "https://www.instagram.com/popular/acme"
    text = "Acme sells coffee and pastries to customers."
    result = agent.verify({"offer": [{"text": text, "source": url, "evidence": text}]}, {url: text})
    assert not result["offer"]


def test_social_search_uses_linked_account_and_respects_budget():
    def unavailable(**kwargs):
        raise RuntimeError("503 service unavailable")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=unavailable))
    home = "https://acme.com"
    post = "https://x.com/acme/status/123"
    title = "Acme introduces a new coffee collection"

    def fetch(url):
        if url == home:
            return {"url": home, "title": "Acme Coffee", "text": "Acme Coffee offers coffee.",
                    "social_links": [profile("https://x.com/acme")]}
        if url == post:
            return {"url": post, "title": title, "text": title}
        raise ValueError("unavailable")

    def search(query):
        if "site:x.com" in query:
            return [{"url": "https://x.com/other/status/456", "title": "Other"},
                    {"url": post, "title": title}]
        return []

    log = []
    snap, *_ = agent.run_agent("Acme", client, search, fetch, lambda *a: log.append(a),
                              {"steps": 10, "tokens": 80000, "usd": 1})
    assert snap["social"]["profiles"][0]["source"] == home
    assert snap["social"]["posts"][0]["source"] == post
    assert sum(x[0] in ("web_search", "fetch_page") for x in log) <= 10
