from api import get, run

companies = list(dict.fromkeys(r["company"] for r in get("/runs") if r["status"] == "done" and "seed" not in r["company"]))
for name in companies[:10]:
    snap = run(name)["snapshot"]
    print(name, "changes:", len(snap["changes"] or []) if snap else "run failed")
