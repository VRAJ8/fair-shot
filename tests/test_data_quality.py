"""Re-run the pipeline's data-quality checks against the database the site ships with.

`pipeline.validate` runs every check against the full warehouse during a build. CI doesn't have the scraped
source cache, so it runs each check whose tables are present in the slim read-only database the agent serves
(`agent/fairshot.duckdb`), plus a check that the committed quality report has no failures.
"""
from __future__ import annotations

import json
import re
import shutil
import warnings
from pathlib import Path

import duckdb
import pytest

from pipeline.validate import CHECKS

ROOT = Path(__file__).resolve().parent.parent
SLIM_DB = ROOT / "agent" / "fairshot.duckdb"
REPORT = ROOT / "data" / "processed" / "quality.json"
TABLE_REF = re.compile(r"\b(?:raw|stg|xwalk|mart|model)\.[a-z_]+")


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    # A copy, so this connection's settings can't clash with the agent's sandboxed one in the same process.
    db = tmp_path_factory.mktemp("db") / SLIM_DB.name
    shutil.copyfile(SLIM_DB, db)
    c = duckdb.connect(str(db), read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="module")
def tables(con) -> set[str]:
    rows = con.execute("SELECT table_schema || '.' || table_name FROM information_schema.tables").fetchall()
    return {r[0] for r in rows}


@pytest.mark.parametrize("name,table,severity,sql", CHECKS, ids=[c[0] for c in CHECKS])
def test_check_passes_on_shipped_data(con, tables, name, table, severity, sql):
    missing = set(TABLE_REF.findall(sql)) - tables
    if missing:
        pytest.skip(f"needs the full warehouse ({', '.join(sorted(missing))})")
    failing = con.execute(sql).fetchall()
    if severity == "warn":
        if failing:
            warnings.warn(f"{name}: {len(failing)} rows flagged")
        return
    assert not failing, f"{name}: {len(failing)} failing rows, e.g. {failing[:3]}"


def test_committed_quality_report_is_clean():
    report = json.loads(REPORT.read_text())
    failed = [c["name"] for c in report["checks"] if c["severity"] == "error" and not c["passed"]]
    assert not failed, f"error-level checks failed in the last build: {failed}"
    assert report["summary"]["total"] == len(CHECKS)
