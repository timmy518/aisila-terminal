"""Small private SQLite store below the deployment's untracked data directory."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3

import secret_vault
from public_sources.errors import SourceError


def path():
    return Path(secret_vault.data_dir()) / "public_sources.sqlite3"


@contextmanager
def connect(*, write=False):
    db = None
    try:
        location = path()
        if location.is_symlink():
            raise SourceError("storage")
        if not write and not location.exists():
            yield None
            return
        if write:
            location.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(location, timeout=4)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        if write:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS collection (
                service TEXT, choice TEXT, meta TEXT NOT NULL, saved TEXT NOT NULL,
                PRIMARY KEY (service,choice))""")
            db.execute("""CREATE TABLE IF NOT EXISTS entry (
                service TEXT, choice TEXT, identifier TEXT, stamp TEXT NOT NULL,
                body TEXT NOT NULL, previous TEXT, edits INTEGER DEFAULT 0, changed TEXT NOT NULL,
                PRIMARY KEY (service, choice, identifier),
                FOREIGN KEY (service,choice) REFERENCES collection ON DELETE CASCADE)""")
            db.execute("""CREATE INDEX IF NOT EXISTS by_period ON entry(service,choice,stamp DESC)""")
            db.execute("""CREATE TABLE IF NOT EXISTS refresh (
                service TEXT, choice TEXT, hours INTEGER NOT NULL, due INTEGER NOT NULL,
                failures INTEGER DEFAULT 0, problem TEXT DEFAULT '', lease TEXT DEFAULT '',
                updated INTEGER DEFAULT 0, PRIMARY KEY (service,choice))""")
        yield db
        if write:
            db.commit()
    except (OSError, sqlite3.Error):
        raise SourceError("storage") from None
    finally:
        if db is not None:
            db.close()
