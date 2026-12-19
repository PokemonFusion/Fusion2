"""Fingerprint a quiesced PostgreSQL database before and after a restore.

Use an explicit libpq service or PGHOST/PGPORT/PGUSER in the environment.
The report includes relation names, counts and hashes, never player rows.
Keep even the report in protected operator storage.
"""

import argparse
import hashlib
import json
import re

import psycopg2
from psycopg2 import sql


class RestoreManifest:
    """Read logical rows, sequence positions and integrity definitions in one snapshot."""

    _literal = r"'[A-Za-z0-9_ -]+'::character varying"
    _array_cast = re.compile(
        rf"ANY \(\(ARRAY\[(?P<items>{_literal}(?:, {_literal})*)\]\)::text\[\]\)"
    )

    @classmethod
    def _canonical_check(cls, row):
        """Match PG16's restored spelling of a literal-only varchar array cast."""
        definition = json.loads(row)
        if definition["kind"] != "constraint" or not definition["definition"].startswith("CHECK ("):
            return row

        def per_item(match):
            """Move only the outer text[] cast onto each constant, preserving order."""
            items = match["items"].split(", ")
            return "ANY (ARRAY[" + ", ".join(f"({item})::text" for item in items) + "])"

        definition["definition"] = cls._array_cast.sub(per_item, definition["definition"])
        return json.dumps(definition, ensure_ascii=False, separators=(",", ":"))

    def __init__(self, connection):
        """Use a dedicated connection, never a game's configured ORM alias."""
        self.connection = connection

    def _digest(self, query, *, canonical_checks=False):
        """Stream sorted PostgreSQL text rows with unambiguous length framing."""
        digest = hashlib.sha256()
        count = 0
        with self.connection.cursor(name="pf2_restore_manifest") as rows:
            rows.execute(query)
            for (row,) in rows:
                if canonical_checks:
                    row = self._canonical_check(row)
                data = row.encode("utf-8")
                digest.update(len(data).to_bytes(8, "big"))
                digest.update(data)
                count += 1
        return {"rows": count, "sha256": digest.hexdigest()}

    def read(self, *, raw_definitions=False):
        """Fail on unreadable relations or row filters instead of omitting data."""
        self.connection.set_session(readonly=True, isolation_level="REPEATABLE READ")
        with self.connection, self.connection.cursor() as cursor:
            cursor.execute("SET LOCAL TIME ZONE 'UTC'")
            cursor.execute("SET LOCAL DateStyle = 'ISO, YMD'")
            cursor.execute("SET LOCAL row_security = off")
            cursor.execute("SET LOCAL search_path = pg_catalog")
            cursor.execute("""
                SELECT n.nspname, c.relname, c.relkind
                FROM pg_class c JOIN pg_namespace n ON c.relnamespace = n.oid
                WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
                  AND c.relkind IN ('r', 'S', 'm')
                ORDER BY 1, 2
            """)
            relations = cursor.fetchall()
            if not any(name == "django_migrations" for _, name, _ in relations):
                raise ValueError("Expected a migrated game database")
            tables, sequences = {}, {}
            for schema, name, kind in relations:
                relation = sql.Identifier(schema, name)
                key = relation.as_string(cursor)
                if kind == "S":
                    cursor.execute(sql.SQL("SELECT last_value, is_called FROM {}").format(relation))
                    sequences[key] = list(cursor.fetchone())
                else:
                    tables[key] = self._digest(sql.SQL(
                        'SELECT row_to_json(t)::text COLLATE "C" FROM ONLY {} AS t ORDER BY 1'
                    ).format(relation))
            integrity = self._digest("""
                SELECT row_to_json(d)::text COLLATE "C" FROM (
                    SELECT n.nspname, c.relname, 'constraint' AS kind, k.conname AS name,
                           pg_get_constraintdef(k.oid) AS definition, k.convalidated::text AS state
                    FROM pg_constraint k JOIN pg_class c ON k.conrelid = c.oid
                    JOIN pg_namespace n ON c.relnamespace = n.oid
                    UNION ALL
                    SELECT n.nspname, c.relname, 'trigger', t.tgname, pg_get_triggerdef(t.oid),
                           t.tgenabled::text
                    FROM pg_trigger t JOIN pg_class c ON t.tgrelid = c.oid
                    JOIN pg_namespace n ON c.relnamespace = n.oid WHERE NOT t.tgisinternal
                    UNION ALL
                    SELECT n.nspname, c.relname, 'index', i.relname, pg_get_indexdef(i.oid),
                           x.indisvalid::text
                    FROM pg_index x JOIN pg_class i ON x.indexrelid = i.oid
                    JOIN pg_class c ON x.indrelid = c.oid
                    JOIN pg_namespace n ON c.relnamespace = n.oid
                ) AS d WHERE nspname !~ '^pg_' AND nspname <> 'information_schema'
                ORDER BY 1
            """, canonical_checks=not raw_definitions)
            return {"tables": tables, "sequences": sequences, "integrity": integrity}


def main():
    """Require a database name and explicit endpoint, with no game settings fallback."""
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    args = parser.parse_args()
    if not (os.environ.get("PGHOST") or os.environ.get("PGSERVICE")):
        parser.error("Set PGHOST or PGSERVICE explicitly.")
    if not args.database or "=" in args.database or "/" in args.database:
        parser.error("Supply a database name, not connection options.")
    connection = psycopg2.connect(dbname=args.database, connect_timeout=5)
    try:
        print(json.dumps(RestoreManifest(connection).read(), sort_keys=True, indent=2))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
