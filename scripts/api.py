"""Tiny client shared by the scheduled re-run and the evals."""
import os, time
import httpx

c = httpx.Client(base_url=os.getenv("API_URL", "http://localhost:8000"),
                 headers={"X-Access-Code": os.environ["ACCESS_CODE"]}, timeout=30)

def get(path):
    return c.get(path).raise_for_status().json()

def run(company):
    run_id = c.post("/runs", json={"company": company}).raise_for_status().json()["id"]
    for _ in range(180):
        data = get(f"/runs/{run_id}")
        if data["run"]["status"] in ("done", "failed"):
            return data
        time.sleep(5)
    raise TimeoutError(company)
