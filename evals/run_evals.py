"""Live quality check (uses API quota): ACCESS_CODE=... python evals/run_evals.py"""
import sys
sys.path.insert(0, "scripts")
from api import run

for name in ["plausible.io", "buttondown.com", "usefathom.com"]:
    d = run(name)
    data = d["snapshot"]["data"] if d["snapshot"] else {}
    filled = [s for s in ("offer", "pricing", "audience", "news") if data.get(s)]
    claims = [x for s in filled for x in data[s]]
    own = sum(name in x["source"] for x in claims)
    print(f"{name}: {d['run']['status']}, sections {len(filled)}/4, claims {len(claims)}, "
          f"from own site {own}, tools used {len(d['steps'])}, cost ${d['run']['cost_usd']}")
