import asyncio, json, logging, os, re, secrets, time
from collections import deque
from contextlib import asynccontextmanager
from google import genai
from google.genai import types
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from . import agent, db, tools

log = logging.getLogger("uvicorn.error")
failures = deque()

def auth(x_access_code: str = Header("")):
    """Every data route needs the code. Only failures count, so brute force is slowed."""
    now = time.monotonic()
    while failures and now - failures[0] > 60:
        failures.popleft()
    if len(failures) >= 10:
        raise HTTPException(429, "Too many wrong codes. Wait a minute.")
    expected = os.getenv("ACCESS_CODE", "")
    if not expected:
        raise HTTPException(503, "ACCESS_CODE is not set on the server")
    if not secrets.compare_digest(x_access_code.encode(), expected.encode()):
        failures.append(now)
        raise HTTPException(401, "Wrong access code")

LOCKED = [Depends(auth)]

@asynccontextmanager
async def lifespan(app):
    db.init()
    yield

app = FastAPI(title="Competitor Snapshot Agent", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
                   allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def security_headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    return r

@app.get("/health")
def health():
    db.q("SELECT 1")
    return {"status": "ok"}

class RunIn(BaseModel):
    company: str = Field(min_length=2, max_length=200)

def key(name):
    return re.sub(r"^https?://(www\.)?|/+$", "", name.strip().lower())

def execute(run_id, company):
    def emit(tool, inp, out, tin, tout):
        db.q("INSERT INTO steps (run_id,tool,input,output,tokens_in,tokens_out) VALUES (%s,%s,%s,%s,%s,%s)",
             (run_id, tool, db.Jsonb(inp), out.replace("\x00", ""), tin, tout))
        db.q("UPDATE runs SET tokens_in=tokens_in+%s, tokens_out=tokens_out+%s, cost_usd=cost_usd+%s WHERE id=%s",
             (tin, tout, agent.cost(tin, tout), run_id))
    try:
        db.q("UPDATE runs SET status='running' WHERE id=%s", (run_id,))
        snap, _, _ = agent.run_agent(company, genai.Client(http_options=types.HttpOptions(
            timeout=60000, retry_options=types.HttpRetryOptions(attempts=3, initial_delay=2))), tools.web_search,
                                     tools.fetch_page, emit, agent.limits())
        old = db.q("SELECT r.company, s.data FROM runs r JOIN snapshots s ON s.run_id=r.id "
                   "WHERE r.id<%s ORDER BY r.id DESC", (run_id,))
        prev = next((o["data"] for o in old if key(o["company"]) == key(company)), None)
        changes = None if prev is None else agent.diff(prev, snap)
        db.q("INSERT INTO snapshots VALUES (%s,%s,%s)",
             (run_id, db.Jsonb(snap), None if changes is None else db.Jsonb(changes)))
        db.q("UPDATE runs SET status='done' WHERE id=%s", (run_id,))
    except Exception as e:
        log.exception("run %s failed", run_id)  # details stay in server logs
        msg = ("Model or search limit reached. Try again later." if "429" in str(e)
               else f"Run failed ({type(e).__name__}). Check the server logs.")
        db.q("UPDATE runs SET status='failed', error=%s WHERE id=%s", (msg, run_id))

@app.post("/runs", status_code=201, dependencies=LOCKED)
def create(body: RunIn, bg: BackgroundTasks):
    if len(body.company.strip()) < 2:
        raise HTTPException(422, "Enter a company name or website")
    busy = db.q("SELECT id, company FROM runs WHERE status IN ('queued','running')")
    for b in busy:
        if key(b["company"]) == key(body.company):
            return {"id": b["id"]}  # double click: reuse the active run
    if len(busy) >= 2:
        raise HTTPException(429, "Two runs are already active. Wait for one to finish.")
    today = db.q("SELECT count(*) n FROM runs WHERE created_at > now() - interval '1 day'")[0]["n"]
    if today >= int(os.getenv("MAX_RUNS_PER_DAY", 30)):
        raise HTTPException(429, "Daily run limit reached")
    run_id = db.q("INSERT INTO runs (company) VALUES (%s) RETURNING id", (body.company.strip(),))[0]["id"]
    bg.add_task(execute, run_id, body.company.strip())
    return {"id": run_id}

@app.get("/runs", dependencies=LOCKED)
def list_runs():
    return db.q("SELECT * FROM runs ORDER BY id DESC LIMIT 50")

@app.get("/runs/{run_id}", dependencies=LOCKED)
def get_run(run_id: int):
    run = db.q("SELECT * FROM runs WHERE id=%s", (run_id,))
    if not run:
        raise HTTPException(404, "Run not found")
    snap = db.q("SELECT data, changes FROM snapshots WHERE run_id=%s", (run_id,))
    return {"run": run[0], "snapshot": snap[0] if snap else None,
            "steps": db.q("SELECT * FROM steps WHERE run_id=%s ORDER BY id", (run_id,))}

@app.delete("/runs/{run_id}", status_code=204, dependencies=LOCKED)
def delete_run(run_id: int):
    if not db.q("DELETE FROM runs WHERE id=%s AND status IN ('done','failed') RETURNING id", (run_id,)):
        raise HTTPException(409, "Run is missing or still active")

@app.get("/runs/{run_id}/stream", dependencies=LOCKED)
async def stream(run_id: int):
    async def events():
        last = 0
        while True:
            run = await asyncio.to_thread(db.q, "SELECT status FROM runs WHERE id=%s", (run_id,))
            for s in await asyncio.to_thread(db.q, "SELECT * FROM steps WHERE run_id=%s AND id>%s ORDER BY id", (run_id, last)):
                last = s["id"]
                yield f"data: {json.dumps(s, default=str)}\n\n"
            if not run or run[0]["status"] in ("done", "failed"):
                yield "event: end\ndata: {}\n\n"
                return
            yield ": ping\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
