from app import agent
from app.budget import request_token_bound
from google.genai import types
from datetime import date


def test_request_bound_grows_with_input():
    short = [types.Content(role="user", parts=[types.Part(text="hello")])]
    long = [types.Content(role="user", parts=[types.Part(text="hello" * 1000)])]
    assert request_token_bound(long, "system", []) > request_token_bound(short, "system", [])


def test_exhausted_budget_never_calls_model():
    class NeverCall:
        @property
        def models(self):
            raise AssertionError("model should not be called")
    log = []
    snap, tin, tout = agent.run_agent("Example", NeverCall(), None, None,
                                    lambda *args: log.append(args),
                                    {"steps": 2, "tokens": 10, "usd": 0.01})
    assert tin == tout == 0
    assert log[0][0] == "limit"
    assert all(not snap[k] for k in agent.SECTIONS)
    assert snap["gaps"]


def test_text_changes_are_reported():
    old = {"audience": [{"text": "Designed for small teams"}]}
    new = {"audience": [{"text": "Designed for large teams"}]}
    assert agent.diff(old, new)[0]["type"] == "changed"


def test_recent_news_requires_a_recent_complete_date():
    today = date(2026, 12, 29)
    assert agent.recent_date("Announced December 2, 2026", today)
    assert agent.recent_date("Released 2026-04-12", today)
    assert not agent.recent_date("Founded in 2017", today)
    assert not agent.recent_date("Announced 2027-01-01", today)

def test_price_claim_needs_product_evidence():
    assert not agent.supported_wording("Greeting cards cost £3.20 GBP", "Regular price £3.20 GBP")
    assert not agent.supported_wording("Pro costs 25 dollars", "Pro costs 20 dollars")
    assert agent.supported_wording("Pro costs 20 dollars", "Pro costs 20 dollars per month")
