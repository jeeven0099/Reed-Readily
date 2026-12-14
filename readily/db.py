"""Readily's databases: connections and schema migrations.

Two stores (docs/ARCHITECTURE.md section 13), each in its own schema, so they work whether they
sit in one Postgres database or two:

    main     schema "readily", the source of truth            DATABASE_URL         db/main/*.sql
    search   schema "search", an index rebuilt from main      SEARCH_DATABASE_URL  db/search/*.sql

Migrations are numbered SQL files (0001_name.sql). `migrate` applies the ones not yet applied, in
order, in one transaction, and records each file's name and SHA-256 in <schema>.schema_migrations.
A file that was applied and then edited is refused: a change to the schema is a new file.
An advisory lock makes two app instances starting at once apply each file only once.

    python readily/db.py migrate main --dsn "host=127.0.0.1 port=54329 user=bench dbname=readily_dev"
    python readily/db.py migrate main --upto 1      # only the policy library (0001)
    python readily/db.py status main --dsn "..."

Without --dsn the store's environment variable is used. The DSN is never printed. A database that is
not on this machine is reached over TLS only (sslmode=require unless the DSN asks for more).
"""
from __future__ import annotations

import argparse, hashlib, os, re, sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Store:
    name: str
    schema: str
    env: str
    folder: Path


STORES = {
    "main": Store("main", "readily", "DATABASE_URL", ROOT / "db" / "main"),
    "search": Store("search", "search", "SEARCH_DATABASE_URL", ROOT / "db" / "search"),
}
FILE = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class MigrationError(RuntimeError):
    pass


def dsn_of(store: Store, dsn: str | None = None) -> str:
    dsn = dsn or os.environ.get(store.env)
    if not dsn:
        raise MigrationError(f"No database given: pass --dsn or set {store.env}.")
    return dsn


LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


def connect_options(dsn: str) -> dict:
    """What connect adds to a DSN: TLS for a database not on this machine (Supabase), and no
    server-side prepared statements, so the connection also works through a transaction pooler
    (Supabase's port 6543)."""
    from psycopg.conninfo import conninfo_to_dict
    info = conninfo_to_dict(dsn)
    host = str(info.get("host") or "")
    remote = not host.startswith("/") and not set(host.split(",")) <= LOCAL_HOSTS
    kw = {"prepare_threshold": None}
    if remote and info.get("sslmode") in (None, "disable", "allow", "prefer"):
        kw["sslmode"] = "require"
    return kw


def connect(dsn: str, **kw):
    import psycopg
    return psycopg.connect(dsn, **{**connect_options(dsn), **kw})


def search_path(conn, store: Store) -> None:
    """Point a connection at a store's schema (the search store also needs pgvector's schema)."""
    if store.name == "search":
        from search_db import open_search
        open_search(conn, store.schema)
    else:
        conn.execute(f"SET search_path TO {_ident(store.schema)}, public")


class Shared:
    """One autocommit connection to a store, shared by the app's threads, opened when first used
    and opened again when the server dropped it (an idle connection to a hosted database can be
    closed at any time). The statement that found it dropped fails; the next one reconnects.
    psycopg runs one statement at a time on a connection; a caller that needs several statements
    in one transaction holds its own lock around conn.transaction()."""

    def __init__(self, store: Store | str, dsn: str | None = None):
        self.store = STORES[store] if isinstance(store, str) else store
        self.dsn = dsn_of(self.store, dsn)
        self._conn = None
        import threading
        self._lock = threading.Lock()

    @property
    def conn(self):
        with self._lock:
            if self._conn is None or self._conn.closed:
                c = connect(self.dsn, autocommit=True)
                search_path(c, self.store)
                self._conn = c
            return self._conn

    def execute(self, *a, **kw):
        return self.conn.execute(*a, **kw)

    def cursor(self, *a, **kw):
        return self.conn.cursor(*a, **kw)

    def transaction(self, *a, **kw):
        return self.conn.transaction(*a, **kw)

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None


def migration_files(folder: Path) -> list[tuple[int, str, str, str]]:
    """(version, file name, SHA-256, SQL) for each migration, in order. Gaps and stray files are refused."""
    out = []
    for f in sorted(folder.glob("*.sql")):
        m = FILE.match(f.name)
        if not m:
            raise MigrationError(f"{f.name}: migration files are named 0001_lower_case.sql")
        raw = f.read_bytes()
        out.append((int(m.group(1)), f.name, hashlib.sha256(raw).hexdigest(), raw.decode("utf-8")))
    versions = [v for v, *_ in out]
    if versions != list(range(1, len(out) + 1)):
        raise MigrationError(f"{folder}: migrations must be numbered 0001, 0002, ... without gaps")
    return out


def _ident(name: str) -> str:
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        raise MigrationError(f"bad schema name {name!r}")
    return name


def applied(conn, schema: str) -> dict[int, tuple[str, str]]:
    """version -> (file name, SHA-256) of the migrations applied to schema (empty if none)."""
    row = conn.execute("SELECT to_regclass(%s)", [f"{_ident(schema)}.schema_migrations"]).fetchone()
    if row[0] is None:
        return {}
    rows = conn.execute(f"SELECT version, name, sha256 FROM {schema}.schema_migrations").fetchall()
    return {v: (n, s) for v, n, s in rows}


def migrate(conn, folder: Path, schema: str, upto: int | None = None) -> list[str]:
    """Apply the pending migrations in folder to schema (those numbered up to `upto`, if given), in
    one transaction. Returns the files applied."""
    files = migration_files(folder)
    if upto is not None and upto not in {v for v, *_ in files}:
        raise MigrationError(f"there is no migration {upto:04d}")
    schema = _ident(schema)
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [f"readily.migrate.{schema}"])
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        conn.execute(f"""CREATE TABLE IF NOT EXISTS {schema}.schema_migrations (
                             version    integer PRIMARY KEY,
                             name       text NOT NULL,
                             sha256     text NOT NULL,
                             applied_at timestamptz NOT NULL DEFAULT now())""")
        done = applied(conn, schema)
        known = {v: (n, s) for v, n, s, _ in files}
        for v, (n, s) in sorted(done.items()):
            if v not in known:
                raise MigrationError(f"{schema}: {n} was applied but its file is missing")
            if known[v] != (n, s):
                raise MigrationError(f"{schema}: {n} was changed after it was applied; "
                                     f"add a new migration instead")
        conn.execute(f"SET LOCAL search_path TO {schema}, public")
        new = []
        for v, n, s, sql in files:
            if v in done or (upto is not None and v > upto):
                continue
            conn.execute(sql)
            conn.execute(f"INSERT INTO {schema}.schema_migrations (version, name, sha256) VALUES (%s, %s, %s)",
                         [v, n, s])
            new.append(n)
    return new


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["migrate", "status"])
    ap.add_argument("store", choices=sorted(STORES))
    ap.add_argument("--dsn", help=f"connection string (default: the store's variable, "
                                  f"{', '.join(s.env for s in STORES.values())})")
    ap.add_argument("--upto", type=int, help="apply the migrations only up to this number (migrate)")
    a = ap.parse_args(argv)
    store = STORES[a.store]
    with connect(dsn_of(store, a.dsn), autocommit=True) as conn:
        if a.action == "migrate":
            new = migrate(conn, store.folder, store.schema, a.upto)
            print(f"{store.schema}: applied {', '.join(new)}" if new else f"{store.schema}: up to date")
        done = applied(conn, store.schema)
        files = migration_files(store.folder)
        for v, n, s, _ in files:
            state = "applied" if done.get(v) == (n, s) else "CHANGED" if v in done else "pending"
            print(f"  {n:40} {state}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except MigrationError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
