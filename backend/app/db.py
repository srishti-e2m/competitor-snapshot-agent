import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

def q(sql, params=None):
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as c:
        cur = c.execute(sql, params)
        return cur.fetchall() if cur.description else []

def init():
    here = Path(__file__).parent
    q((here / "schema.sql").read_text())
    if os.getenv("SEED") == "1":
        q((here / "seed.sql").read_text())
    q("UPDATE runs SET status='failed', error='server restarted' WHERE status IN ('queued','running')")
