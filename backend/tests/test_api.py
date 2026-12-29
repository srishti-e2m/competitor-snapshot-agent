from fastapi.testclient import TestClient
from app import main

client = TestClient(main.app)

def post(code):
    return client.post("/runs", json={"company": "Acme"}, headers={"X-Access-Code": code})

def test_wrong_code_rejected_then_rate_limited(monkeypatch):
    monkeypatch.setenv("ACCESS_CODE", "secret")
    main.failures.clear()
    assert [post("nope").status_code for _ in range(11)] == [401] * 10 + [429]

def test_closed_when_code_unset(monkeypatch):
    monkeypatch.delenv("ACCESS_CODE", raising=False)
    main.failures.clear()
    assert post("").status_code == 503

def test_reading_needs_code(monkeypatch):
    monkeypatch.setenv("ACCESS_CODE", "secret")
    main.failures.clear()
    for path in ["/runs", "/runs/1", "/runs/1/stream"]:
        assert client.get(path).status_code == 401
