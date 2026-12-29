from types import SimpleNamespace as N
import pytest
from google.genai import types
from app import agent, tools

PAGE = {"url": "https://a.com", "text": "Acme Pro costs 20 dollars per month"}

def fake(*turns):
    it = iter(turns)
    def generate_content(**_):
        name, args = next(it)
        part = types.Part(function_call=types.FunctionCall(id="t", name=name, args=args))
        return N(usage_metadata=N(prompt_token_count=100, candidates_token_count=10, thoughts_token_count=None),
                 candidates=[N(content=types.Content(role="model", parts=[part]))])
    return N(models=N(generate_content=generate_content))

def test_step_limit_and_citation_check():
    good = {"text": "Pro is $20/month", "source": PAGE["url"], "evidence": "costs 20 dollars per month"}
    bad = {"text": "Invented", "source": PAGE["url"], "evidence": "raised fifty million"}
    client = fake(("fetch_page", {"url": PAGE["url"]}), ("submit_snapshot", {"pricing": [good, bad]}))
    log = []
    snap, tin, _ = agent.run_agent("Acme", client, None, lambda u: PAGE,
                                   lambda *a: log.append(a[0]), {"steps": 1, "tokens": 10000, "usd": 1})
    assert [c["text"] for c in snap["pricing"]] == ["Pro is $20/month"]
    assert "limit" in log and "step limit" in snap["gaps"][0] and tin == 200

def test_diff_flags_price_change():
    old = {"pricing": [{"text": "Pro is $20 a month"}]}
    new = {"pricing": [{"text": "Pro is $25 a month"}]}
    assert agent.diff(old, new)[0]["type"] == "changed"

def test_scripts_stripped():
    assert tools.clean_html("<p>Hi</p><script>evil()</script>") == "Hi"

@pytest.mark.parametrize("url", ["http://127.0.0.1", "http://169.254.169.254", "file:///etc/passwd"])
def test_private_urls_blocked(url):
    with pytest.raises(ValueError):
        tools.assert_public(url)

def test_rejected_claim_gets_one_repair():
    bad = {"text": "Acme Pro costs 20 dollars per month", "source": "https://a.com", "evidence": "not on the page at all"}
    good = {**bad, "source": "https://www.a.com/", "evidence": "costs 20 dollars per month"}
    client = fake(("fetch_page", {"url": PAGE["url"]}), ("submit_snapshot", {"pricing": [bad]}),
                  ("submit_snapshot", {"pricing": [good]}))
    snap, *_ = agent.run_agent("Acme", client, None, lambda u: PAGE, lambda *a: None,
                               {"steps": 5, "tokens": 10000, "usd": 1})
    assert len(snap["pricing"]) == 1

def test_search_citation_is_read_before_acceptance():
    claim = {"text": "Acme Pro costs 20 dollars per month", "source": PAGE["url"],
             "evidence": "Acme Pro costs 20 dollars per month"}
    client = fake(("web_search", {"query": "Acme pricing"}),
                  ("submit_snapshot", {"pricing": [claim]}))
    events = []
    snap, *_ = agent.run_agent("Acme", client,
        lambda q: [{"url": PAGE["url"], "text": "search result"}],
        lambda u: PAGE, lambda *a: events.append(a[0]),
        {"steps": 3, "tokens": 20000, "usd": 1})
    assert len(snap["pricing"]) == 1
    assert "fetch_page" in events
