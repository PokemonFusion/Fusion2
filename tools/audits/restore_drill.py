"""Rehearse a complete logical restore on the approved disposable local cluster.

This tool has no live or in-place mode. It intentionally accepts only the local
fixture names, an explicit data directory and port, and a new output directory.
Start the fixture cluster and supply libpq authentication separately.
"""

import argparse
from contextlib import closing
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import psycopg2

from restore_manifest import RestoreManifest


class FixtureDrill:
    """Fail closed unless source and destination are on the named local cluster."""

    source = "pf2_dec_source"
    destination = "pf2_dec_restore"
    user = "pf2_local"
    host = "127.0.0.1"

    def __init__(self, data, port, output):
        """Require a fresh sibling of the resolved cluster, outside its data tree."""
        self.data = data.resolve(strict=True)
        self.output = output.resolve()
        if self.data.name != "pgdata" or self.output.parent != self.data.parent:
            raise ValueError("Use the dedicated pgdata and a new sibling directory")
        if output.is_symlink() or self.output == self.data or not 1024 <= port <= 65535:
            raise ValueError("Unsafe directory or port")
        self.port = port
        self.env = {k: v for k, v in os.environ.items()
                    if not k.upper().startswith("PG") or k.upper() in ("PGPASSWORD", "PGPASSFILE")}
        self.env.update(PGHOST=self.host, PGPORT=str(port), PGUSER=self.user, PGCONNECT_TIMEOUT="5")
        self.report = {"source": self.source, "destination": self.destination}

    def connect(self, name):
        """Pin the endpoint independently of game settings and service aliases."""
        return psycopg2.connect(dbname=name, host=self.host, hostaddr=self.host, port=self.port,
                                user=self.user, connect_timeout=5)

    def verify(self, name, *, new=False):
        """Compare server identity and refuse other clients or any existing target."""
        with closing(self.connect(name)) as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(),
                       current_setting('data_directory'), current_setting('listen_addresses'),
                       current_setting('server_version'), pg_is_in_recovery()
            """)
            row = cur.fetchone()
            if (row[:4] != (name, self.user, self.host, self.port)
                    or Path(row[4]).resolve(strict=True) != self.data
                    or row[5] != self.host or row[7]):
                raise RuntimeError("Unexpected database, cluster, interface or role")
            self.report["server_version"] = row[6]
            cur.execute("SELECT 1 FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
                        (name,))
            if cur.fetchone():
                raise RuntimeError("Quiesce all other fixture clients before continuing")
            if new:
                cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (self.destination,))
                if cur.fetchone():
                    raise RuntimeError("Destination already exists. Never overwrite or reuse it.")

    def manifest(self, database, label):
        """Save full private evidence and return the logical state for comparison."""
        with closing(self.connect(database)) as conn:
            state = RestoreManifest(conn).read()
        with (self.output / (label + ".json")).open("x", encoding="utf-8") as file:
            json.dump(state, file, sort_keys=True, indent=2)
        return state

    def run(self):
        """Create a new database only after the archive and preflight checks pass."""
        start = time.monotonic()
        self.verify(self.source, new=True)
        self.output.mkdir(mode=0o700)
        self.report["snapshot_utc"] = datetime.now(UTC).isoformat()
        before = self.manifest(self.source, "source-before")
        archive = self.output / "source.dump"
        dump_start = time.monotonic()
        with archive.open("xb") as file:
            subprocess.run(["pg_dump", "-Fc", "-d", self.source], stdout=file, check=True, env=self.env)
        self.report["dump_seconds"] = round(time.monotonic() - dump_start, 3)
        with archive.open("rb") as file:
            self.report["sha256"] = hashlib.file_digest(file, "sha256").hexdigest()
        self.report["bytes"] = archive.stat().st_size
        with (self.output / "archive.list").open("xb") as file:
            subprocess.run(["pg_restore", "--list", archive], stdout=file, check=True, env=self.env)
        self.verify(self.source, new=True)
        with closing(self.connect(self.source)) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("CREATE DATABASE pf2_dec_restore TEMPLATE template0")
        self.verify(self.destination)
        with archive.open("rb") as file:
            if hashlib.file_digest(file, "sha256").hexdigest() != self.report["sha256"]:
                raise RuntimeError("Archive changed")
        restore_start = time.monotonic()
        subprocess.run(["pg_restore", "--exit-on-error", "--no-owner", "-d", self.destination, archive],
                       check=True, env=self.env)
        self.report["restore_seconds"] = round(time.monotonic() - restore_start, 3)
        self.verify(self.source)
        self.verify(self.destination)
        restored = self.manifest(self.destination, "restored")
        after = self.manifest(self.source, "source-after")
        if before != after or before != restored:
            raise RuntimeError("Logical state changed. Hold for inspection before starting a game.")
        self.report.update(tables=len(before["tables"]), sequences=len(before["sequences"]),
                           rows=sum(item["rows"] for item in before["tables"].values()),
                           integrity=before["integrity"], seconds=round(time.monotonic() - start, 3),
                           verified_utc=datetime.now(UTC).isoformat())
        result = json.dumps(self.report, indent=2)
        (self.output / "verified.json").write_text(result, encoding="utf-8")
        print(result)


def main():
    """Require explicit cluster identity and a fresh, private archive directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pgdata", required=True, type=Path)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    FixtureDrill(args.pgdata, args.port, args.output).run()


if __name__ == "__main__":
    main()
