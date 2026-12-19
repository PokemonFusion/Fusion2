"""Regression checks for PostgreSQL 16 constraint rendering after pg_restore."""

import json

from tools.audits.restore_manifest import RestoreManifest


def fingerprint_input(definition, kind="constraint", state="true"):
    """Use the same catalog row shape as the isolated dump comparison."""
    row = json.dumps({"kind": kind, "definition": definition, "state": state}, separators=(",", ":"))
    return RestoreManifest._canonical_check(row)


def test_pg16_array_cast_and_individual_casts_compare_equal():
    """The same literal values survive a change in the position of the text cast."""
    before = "CHECK (state = ANY ((ARRAY['first'::character varying, 'next'::character varying])::text[]))"
    after = "CHECK (state = ANY (ARRAY[('first'::character varying)::text, ('next'::character varying)::text]))"
    assert fingerprint_input(before) == fingerprint_input(after)
    for changed in (after.replace("next", "last"), after.replace("=", "<>"),
                    after.replace("::text", "::citext"), after.replace("state", "flag")):
        assert fingerprint_input(before) != fingerprint_input(changed)
    assert fingerprint_input(before) != fingerprint_input(after, state="false")
    assert fingerprint_input(before, kind="index") != fingerprint_input(after, kind="index")


def test_nonliteral_or_unrecognized_expression_stays_exact():
    """An unknown form remains a mismatch requiring inspection."""
    for item in ("name", "lower(name)", "'next, item'", "'a''b'"):
        before = f"CHECK (state = ANY ((ARRAY[{item}::character varying])::text[]))"
        assert json.loads(fingerprint_input(before))["definition"] == before
