"""Opt-in schedules are server-local. No free-text queries or credentialed sources."""
from time import time
from uuid import uuid4

from public_sources.errors import SourceError
from public_sources.registry import PROVIDERS
from public_sources.storage import connect

HOURS = (6, 12, 24, 168)


def allowed(service, query):
    spec = PROVIDERS.get(service) if type(service) is str else None
    if (not spec or not spec.scheduled or not spec.choices or spec.vault_name
            or spec.contract or type(query) is not str or query not in spec.choices):
        raise SourceError("input")
    return spec


def configure(service, query, hours):
    allowed(service, query)
    if type(hours) is not int or hours not in (0,) + HOURS:
        raise SourceError("input")
    with connect(write=True) as db:
        if hours == 0:
            db.execute("DELETE FROM refresh WHERE service=? AND choice=?", (service, query))
        else:
            # Activation and cadence changes do not issue an immediate request.
            db.execute("""INSERT INTO refresh(service,choice,hours,due) VALUES (?,?,?,?)
                ON CONFLICT(service,choice) DO UPDATE SET hours=excluded.hours, due=excluded.due,
                failures=0, problem='', lease=''""", (service, query, hours, int(time()) + hours * 3600))
    return {"hours":hours}


def plans():
    items = []
    with connect() as db:
        if db is not None and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='refresh'").fetchone():
            for r in db.execute("SELECT service,choice,hours,due,updated,failures,problem FROM refresh ORDER BY due"):
                spec = allowed(r["service"], r["choice"])
                items.append(dict(r, label=spec.label, title=spec.choices[r["choice"]]))
    return {"items":items,"intervals":list(HOURS)}


def claim():
    now = int(time())
    if not any(x["due"] <= now for x in plans()["items"]):
        return None
    with connect(write=True) as db:
        row = db.execute("SELECT * FROM refresh WHERE due<=? ORDER BY due LIMIT 1", (now,)).fetchone()
        if row is None:
            return None
        name, key = row["service"], row["choice"]
        allowed(name, key)
        token = uuid4().hex
        db.execute("UPDATE refresh SET lease=?,due=? WHERE service=? AND choice=?",(token,now+300,name,key))
        return (name,key,token)


def finish(lease, error=""):
    now = int(time())
    with connect(write=True) as db:
        row = db.execute("SELECT hours,failures FROM refresh WHERE lease=?", (lease,)).fetchone()
        if not row or not lease:
            return
        n = min(12, row["failures"]+1) if error else 0
        normal = row["hours"]*3600
        delay = min(normal, 900 * 2**(n-1)) if n else normal
        db.execute("""UPDATE refresh SET failures=?, problem=?, due=?, lease='',
            updated=CASE WHEN ?=0 THEN ? ELSE updated END WHERE lease=?""", (n,error,now+delay,n,now,lease))
