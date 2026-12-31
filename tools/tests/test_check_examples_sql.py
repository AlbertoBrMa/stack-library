import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import check_examples_sql
import psycopg
import pytest
from sql_blocks import missing_order_by, parse_chapter

DSN = os.environ.get("LIBRO_PG_DSN", check_examples_sql.DEFAULT_DSN)
DEMO = """CREATE TABLE clientes (
    id int PRIMARY KEY, nombre text NOT NULL, activo boolean, alta timestamptz
);
INSERT INTO clientes VALUES (1, 'Ana', true, '2026-01-31 10:00:00+00'), (2, 'Luis', NULL, NULL);
SELECT id, nombre, activo, alta FROM clientes ORDER BY id;
-- => 1 | Ana | t | 2026-01-31 10:00:00+00
-- => 2 | Luis | NULL | NULL
-- error: SQLSTATE 23505
INSERT INTO clientes VALUES (1, 'Repetida', false, NULL);"""


def chapter(tmp_path: Path, name: str, *blocks: str) -> str:
    body = "\n".join(f"```sql\n{block}\n```\n" for block in blocks)
    path = tmp_path / name
    path.write_text(f"# Capítulo de prueba\n\n{body}", encoding="utf-8")
    return str(path)


@pytest.fixture
def pg() -> Iterator[psycopg.Connection[Any]]:
    try:
        conn: psycopg.Connection[Any] = psycopg.connect(DSN, autocommit=True, connect_timeout=5)
    except psycopg.Error as error:
        pytest.skip(f"no hay PostgreSQL en LIBRO_PG_DSN o en el valor por defecto: {error}")
    yield conn
    conn.close()


def schema_exists(conn: psycopg.Connection[Any], name: str) -> bool:
    row = conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (name,)).fetchone()
    return row is not None


def free_schema(conn: psycopg.Connection[Any], name: str) -> None:
    if schema_exists(conn, name):
        pytest.skip(f"el esquema {name} ya existe en el servidor; no se toca")


def test_success_with_rows_null_booleans_and_expected_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    code = check_examples_sql.main([chapter(tmp_path, "91-demo.md", DEMO)])
    out = capsys.readouterr().out
    assert code == 0, out
    assert "== 91-demo.md: 1 bloques, 2 filas comprobadas -> OK" in out
    assert not schema_exists(pg, "c91")


def test_block_count_and_format_of_numeric_and_timestamp(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    block = (
        "SELECT 120.50::numeric AS total, '2026-01-31 10:00:00+00'::timestamptz AS t ORDER BY 1;\n"
        "-- => 120.50 | 2026-01-31 10:00:00+00"
    )
    code = check_examples_sql.main([chapter(tmp_path, "91-format.md", block, "SELECT 1;")])
    out = capsys.readouterr().out
    assert code == 0, out
    assert "2 bloques, 1 filas comprobadas, 1 filas sin comprobar -> OK" in out


def test_different_row_fails_with_expected_and_obtained(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    wrong = DEMO.replace("-- => 2 | Luis | NULL | NULL", "-- => 2 | Luis | f | NULL")
    code = check_examples_sql.main([chapter(tmp_path, "91-wrong.md", wrong)])
    out = capsys.readouterr().out
    assert code == 1
    assert "-> FALLO" in out
    assert "esperado «2 | Luis | f | NULL»" in out
    assert "obtenido «2 | Luis | NULL | NULL»" in out


def test_wrong_sqlstate_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    wrong = DEMO.replace("SQLSTATE 23505", "SQLSTATE 23503")
    code = check_examples_sql.main([chapter(tmp_path, "91-state.md", wrong)])
    out = capsys.readouterr().out
    assert code == 1
    assert "SQLSTATE esperado 23503, obtenido 23505" in out


def test_expected_error_that_does_not_fail_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    block = "CREATE TABLE t (a int);\n-- error: SQLSTATE 23505\nINSERT INTO t VALUES (1);"
    code = check_examples_sql.main([chapter(tmp_path, "91-noerror.md", block)])
    assert code == 1
    assert "se esperaba el error 23505" in capsys.readouterr().out


def test_rows_expected_from_statement_without_rows_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    block = "CREATE TABLE t (a int);\n-- => 1"
    code = check_examples_sql.main([chapter(tmp_path, "91-norows.md", block)])
    assert code == 1
    assert "no devuelve filas" in capsys.readouterr().out


def test_orphan_row_annotation_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c91")
    block = "-- => 1\nSELECT 1 ORDER BY 1;"
    code = check_examples_sql.main([chapter(tmp_path, "91-orphan.md", block)])
    assert code == 1
    assert "-- => sin sentencia justo encima" in capsys.readouterr().out


def test_schema_is_dropped_when_chapter_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c92")
    block = "CREATE TABLE t (a int);\nSELECT 1/0;"
    code = check_examples_sql.main([chapter(tmp_path, "92-fails.md", block)])
    assert code == 1
    assert "error inesperado" in capsys.readouterr().out
    assert not schema_exists(pg, "c92")


def test_failing_chapter_does_not_stop_the_next_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c93")
    free_schema(pg, "c94")
    bad = chapter(tmp_path, "93-bad.md", "SELECT 1/0;")
    good = chapter(tmp_path, "94-good.md", "SELECT 2 AS dos ORDER BY 1;\n-- => 2")
    code = check_examples_sql.main([bad, good])
    out = capsys.readouterr().out
    assert code == 1
    assert "== 93-bad.md" in out
    assert "== 94-good.md: 1 bloques, 1 filas comprobadas -> OK" in out
    assert not schema_exists(pg, "c93")
    assert not schema_exists(pg, "c94")


def test_existing_schema_is_reported_and_not_touched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c95")
    pg.execute("CREATE SCHEMA c95")
    try:
        pg.execute("CREATE TABLE c95.guardado (a int)")
        code = check_examples_sql.main([chapter(tmp_path, "95-existe.md", "SELECT 1;")])
        assert code == 1
        assert "preparación del esquema c95" in capsys.readouterr().out
        assert schema_exists(pg, "c95")
    finally:
        pg.execute("DROP SCHEMA IF EXISTS c95 CASCADE")


def test_begin_and_rollback_inside_the_chapter_work(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pg: psycopg.Connection[Any]
) -> None:
    free_schema(pg, "c96")
    block = (
        "CREATE TABLE t (a int);\n"
        "BEGIN;\nINSERT INTO t VALUES (1);\nROLLBACK;\n"
        "SELECT count(*) FROM t ORDER BY 1;\n-- => 0"
    )
    code = check_examples_sql.main([chapter(tmp_path, "96-tx.md", block)])
    assert code == 0, capsys.readouterr().out
    assert not schema_exists(pg, "c96")


def test_orphan_annotation_and_missing_order_by_are_parse_problems() -> None:
    _, problems = parse_chapter("```sql\n-- => 1\nSELECT 1;\n-- => 1\n```\n")
    assert any("sin sentencia justo encima" in p for p in problems)
    assert any("sin ORDER BY" in p for p in problems)


def test_error_without_statement_below_is_a_parse_problem() -> None:
    _, problems = parse_chapter("```sql\n-- error: SQLSTATE 23505\n\nSELECT 1;\n```\n")
    assert any("no va justo encima" in p for p in problems)


def test_semicolons_inside_strings_dollar_quotes_and_comments_do_not_split() -> None:
    markdown = (
        "```sql\n"
        "DO $$ BEGIN PERFORM 1; END $$;\n"
        "SELECT 'a;b' AS x /* ; */ ORDER BY 1;\n"
        "-- => a;b\n"
        "```\n"
    )
    stmts, problems = parse_chapter(markdown)
    assert problems == []
    assert [s.rows for s in stmts] == [None, ["a;b"]]


def test_order_by_inside_window_does_not_count_as_top_level() -> None:
    assert missing_order_by("SELECT row_number() OVER (ORDER BY a) FROM t")
    assert not missing_order_by("SELECT a FROM t ORDER BY a")
    assert not missing_order_by("INSERT INTO t VALUES (1) RETURNING a")
