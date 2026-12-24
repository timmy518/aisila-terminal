"""Bounded local retention of approved public issues and indicator observations."""
import json

from public_sources.errors import SourceError
from public_sources.registry import PROVIDERS
from public_sources.storage import connect

KEEP_ISSUES = 520
KEEP_VALUES = 360


def _fixed(service, query):
    spec = PROVIDERS.get(service) if isinstance(service, str) else None
    if not spec or not spec.scheduled or not spec.choices or type(query) is not str or query not in spec.choices:
        raise SourceError("input")
    return spec


def _encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _decode(text):
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except (ValueError, RecursionError):
        pass
    raise SourceError("storage")


def store(service, query, result, *, lease=None):
    spec = _fixed(service, query)
    if result["card"] != spec.card or result["service"] != service:
        raise SourceError("input")
    stamp = result["retrieved"]
    meta = {k:result[k] for k in ("service","card","caption","retrieved","series") if k in result}
    keep = KEEP_VALUES if "series" in meta else KEEP_ISSUES
    with connect(write=True) as db:
        if lease is not None and not db.execute(
            "SELECT 1 FROM refresh WHERE service=? AND choice=? AND lease=?", (service,query,lease)
        ).fetchone():
            return
        row = db.execute("SELECT meta FROM collection WHERE service=? AND choice=?", (service,query)).fetchone()
        if row:
            old, new = _decode(row["meta"]).get("series",{}), meta.get("series",{})
            if any(old.get(k) != new.get(k) for k in ("id","frequency","unit")):
                # Never stitch observations across a unit or periodicity change.
                raise SourceError("format")
        db.execute("""INSERT INTO collection(service,choice,meta,saved) VALUES (?,?,?,?)
            ON CONFLICT(service,choice) DO UPDATE SET meta=excluded.meta, saved=excluded.saved""",
            (service,query,_encode(meta),stamp))
        db.executemany("""INSERT INTO entry(service,choice,identifier,stamp,body,changed) VALUES (?,?,?,?,?,?)
            ON CONFLICT(service,choice,identifier) DO UPDATE SET
            stamp=excluded.stamp, previous=entry.body, body=excluded.body,
            edits=entry.edits+1, changed=excluded.changed WHERE entry.body != excluded.body""",
            [(service,query,r["key"],r["date"],_encode(r),stamp) for r in result["records"]])
        db.execute("""DELETE FROM entry WHERE rowid IN (SELECT rowid FROM entry
            WHERE service=? AND choice=? ORDER BY stamp DESC, identifier DESC LIMIT -1 OFFSET ?)""",
            (service,query,keep))


def index():
    items = []
    with connect() as db:
        if db is not None:
            rows = db.execute("""SELECT c.service, c.choice, c.saved, COUNT(e.identifier) AS n,
                COALESCE(SUM(e.edits),0) AS revisions FROM collection c
                LEFT JOIN entry e USING(service,choice) GROUP BY c.service,c.choice ORDER BY c.saved DESC""")
            for row in rows:
                name, key = row["service"], row["choice"]
                spec = _fixed(name, key)
                items.append(dict(service=name, choice=key, label=spec.label, title=spec.choices[key],
                                  saved=row["saved"], count=row["n"], revisions=row["revisions"]))
    return {"collections":items}


def load(service, query):
    _fixed(service,query)
    with connect() as db:
        if db is None:
            raise SourceError("missing")
        row = db.execute("SELECT meta FROM collection WHERE service=? AND choice=?", (service,query)).fetchone()
        if not row:
            raise SourceError("missing")
        result = _decode(row["meta"])
        records = []
        for x in db.execute("""SELECT body, previous, edits, changed FROM entry WHERE service=? AND choice=?
                            ORDER BY stamp DESC, identifier DESC""",(service,query)):
            item = _decode(x["body"])
            if x["edits"]:
                prev = _decode(x["previous"])
                item["fields"]["변경 감지"] = f"{x['edits']}회 · {x['changed']}"
                item["fields"]["직전 기록"] = prev["fields"].get("관측값",prev["title"])
            records.append(item)
        result.update(archived=True, records=records, choice=query, caption="로컬 보관 · "+_fixed(service,query).choices[query])
        return result


def remove(service, query, confirm):
    _fixed(service,query)
    if confirm != "remove-local-copy":
        raise SourceError("input")
    with connect(write=True) as db:
        if db.execute("SELECT 1 FROM refresh WHERE service=? AND choice=?", (service,query)).fetchone():
            raise SourceError("active")
        cursor = db.execute("DELETE FROM collection WHERE service=? AND choice=?",(service,query))
        return {"removed":cursor.rowcount == 1}
