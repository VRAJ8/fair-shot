"""The AI analyst writes its own SQL, so the tool it calls must only ever read the warehouse."""
from __future__ import annotations

import pytest

from agent.server import MAX_ROWS, execute_readonly


def test_select_returns_columns_and_rows():
    out = execute_readonly("SELECT 1 AS one, 'a' AS letter")
    assert out == {"columns": ["one", "letter"], "rows": [[1, "a"]], "truncated": False}


def test_with_queries_are_allowed():
    out = execute_readonly("WITH t AS (SELECT 2 AS n) SELECT n * 2 AS doubled FROM t")
    assert out["rows"] == [[4]]


def test_queries_the_warehouse():
    out = execute_readonly("SELECT count(*) AS n FROM model.fair_value")
    assert out["rows"][0][0] > 0


def test_results_are_capped():
    out = execute_readonly("SELECT * FROM range(1000)")
    assert len(out["rows"]) == MAX_ROWS
    assert out["truncated"] is True


def test_keywords_inside_string_literals_are_fine():
    assert execute_readonly("SELECT 'drop table' AS phrase")["rows"] == [["drop table"]]


@pytest.mark.parametrize("query", [
    "SELECT 1; SELECT 2",
    "SELECT 1; DROP TABLE model.fair_value",
])
def test_rejects_multiple_statements(query):
    with pytest.raises(ValueError, match="one statement"):
        execute_readonly(query)


@pytest.mark.parametrize("query", [
    "DROP TABLE model.fair_value",
    "DELETE FROM model.fair_value",
    "INSERT INTO stg.cap VALUES (1)",
    "PRAGMA database_list",
    "ATTACH 'other.duckdb'",
])
def test_rejects_non_select_statements(query):
    with pytest.raises(ValueError, match="SELECT / WITH"):
        execute_readonly(query)


@pytest.mark.parametrize("query", [
    "WITH x AS (SELECT 1) SELECT * FROM x UNION ALL SELECT 1 FROM (SELECT 1) t WHERE 1 = 0 OR EXISTS (COPY stg.cap TO 'out.csv')",
    "SELECT * FROM (SELECT 1) t WHERE 1 = 1 AND (SET threads = 1) IS NULL",
])
def test_rejects_forbidden_keywords_inside_selects(query):
    with pytest.raises(ValueError, match="not allowed"):
        execute_readonly(query)


def test_cannot_read_the_file_system():
    with pytest.raises(Exception, match="(?i)permission|file system"):
        execute_readonly("SELECT * FROM read_csv('/etc/hostname')")
