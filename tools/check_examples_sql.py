"""Ejecuta los bloques ```sql de cada capítulo contra PostgreSQL y comprueba sus anotaciones.

Uso: .venv/bin/python tools/check_examples_sql.py <archivos.md...>
Conexión: variable LIBRO_PG_DSN; por defecto, el PostgreSQL 19 del proyecto (127.0.0.1:55433).
Para cada capítulo (NN = número del nombre del archivo, p. ej. 02 para 02-select-logical-order.md):
  1. abre una conexión propia en modo autocommit, fija la zona horaria UTC y crea el esquema cNN;
  2. ejecuta cada sentencia en orden, con search_path = cNN; `-- => a | b` compara las filas
     (en orden, texto de PostgreSQL, NULL, t/f) y `-- error: SQLSTATE xxxxx` exige ese error;
  3. borra el esquema con DROP SCHEMA ... CASCADE en un `finally`, también si el capítulo falla,
     y solo si lo creó esta ejecución (si ya existía, falla sin tocarlo).
Por qué autocommit y no una transacción que termine en rollback: los capítulos de transacciones
usan BEGIN, COMMIT y ROLLBACK; dentro de una transacción ajena, COMMIT lo confirmaría todo y un
BEGIN daría error. Así el libro se ejecuta como en psql, y el borrado final deja la base igual.
Un error inesperado detiene su capítulo (sus bloques siguientes no se ejecutan) y se sigue con el
siguiente. Las filas de consultas sin `-- =>` no fallan, pero se cuentan como «sin comprobar».
Los errores de escritura (`-- =>` o `-- error:` sueltos, consulta comprobada sin ORDER BY) fallan.
Formato de la sentencia y de las anotaciones: tools/sql_blocks.py.
Termina con código 1 si algún capítulo falla.
"""

import os
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path
from typing import Any

import psycopg
from psycopg.pq import TransactionStatus
from psycopg.types.string import TextLoader
from sql_blocks import SQL_BLOCK, SQL_FENCE, Stmt, parse_chapter

DEFAULT_DSN = "postgresql://postgres:libro@127.0.0.1:55433/libro"
CHAPTER_NUMBER = re.compile(r"^(\d+)-")
SESSION = ("SET TIME ZONE 'UTC'", "SET DateStyle TO 'ISO, YMD'", "SET statement_timeout = '30s'")
TEXT_WIDTH = 120
USAGE = "Uso: .venv/bin/python tools/check_examples_sql.py <archivos.md...>\n"


class UnexpectedError(Exception):
    def __init__(self, where: str, text: str) -> None:
        super().__init__(f"{where}\n      {text}")


@dataclass
class Tally:
    rows_checked: int = 0
    rows_unchecked: int = 0


def schema_for(chapter: Path) -> str | None:
    match = CHAPTER_NUMBER.match(chapter.name)
    return None if match is None else f"c{match.group(1)}"


def first_line(error: BaseException) -> str:
    lines = str(error).strip().splitlines()
    return lines[0] if lines else type(error).__name__


def short(sql: str) -> str:
    return " ".join(sql.split())[:TEXT_WIDTH]


def format_row(row: Iterable[Any]) -> str:
    return " | ".join("NULL" if value is None else value for value in row)


def compare_rows(where: str, expected: list[str], got: list[str]) -> list[str]:
    if expected == got:
        return []
    problems = [f"{where}\n      filas esperadas {len(expected)}, obtenidas {len(got)}"]
    if len(expected) == len(got):
        problems = []
    for index, (want, have) in enumerate(zip_longest(expected, got), start=1):
        if want != have:
            problems.append(
                f"{where}\n      fila {index}: esperado «{want or '(ninguna)'}» "
                f"| obtenido «{have or '(ninguna)'}»"
            )
    return problems


def run_statement(conn: psycopg.Connection[Any], stmt: Stmt, tally: Tally) -> list[str]:
    where = f"bloque {stmt.block}, línea {stmt.line}: {short(stmt.sql)}"
    try:
        cursor = conn.execute(stmt.sql)
    except psycopg.Error as error:
        if stmt.sqlstate is None:
            raise UnexpectedError(where, f"error inesperado: {first_line(error)}") from error
        if error.sqlstate == stmt.sqlstate:
            return []
        return [f"{where}\n      SQLSTATE esperado {stmt.sqlstate}, obtenido {error.sqlstate}"]
    if stmt.sqlstate is not None:
        return [f"{where}\n      se esperaba el error {stmt.sqlstate} y la sentencia terminó bien"]
    if cursor.description is None:
        if stmt.rows is None:
            return []
        return [f"{where}\n      tiene filas anotadas, pero no devuelve filas"]
    rows = cursor.fetchall()
    if stmt.rows is None:
        tally.rows_unchecked += len(rows)
        return []
    tally.rows_checked += len(stmt.rows)
    return compare_rows(where, stmt.rows, [format_row(row) for row in rows])


def drop_schema(conn: psycopg.Connection[Any], schema: str) -> list[str]:
    try:
        if conn.info.transaction_status != TransactionStatus.IDLE:
            conn.execute("ROLLBACK")  # un BEGIN del libro que se quedó abierto o con error
        conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
    except psycopg.Error as error:
        return [f"no se ha podido borrar el esquema {schema}: {first_line(error)}"]
    return []


def run_chapter(
    conn: psycopg.Connection[Any], schema: str, stmts: list[Stmt], tally: Tally
) -> list[str]:
    problems: list[str] = []
    created = False
    try:
        for (oid,) in conn.execute("SELECT oid FROM pg_type").fetchall():
            conn.adapters.register_loader(int(oid), TextLoader)  # texto de PostgreSQL, como psql
        for setting in SESSION:
            conn.execute(setting)
        conn.execute(f"CREATE SCHEMA {schema}")
        created = True
        conn.execute(f"SET search_path TO {schema}")
        for stmt in stmts:
            problems += run_statement(conn, stmt, tally)
    except UnexpectedError as error:
        problems.append(str(error))
    except psycopg.Error as error:
        problems.append(f"preparación del esquema {schema}: {first_line(error)}")
    finally:
        if created:
            problems += drop_schema(conn, schema)
    return problems


def check_chapter(dsn: str, chapter: Path) -> bool:
    try:
        text = chapter.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"== {chapter.name}: no se puede leer: {error}\n")
        return False
    stmts, problems = parse_chapter(text)
    blocks = len(SQL_BLOCK.findall(text))
    if (missing := len(SQL_FENCE.findall(text)) - blocks) > 0:
        problems.insert(0, f"SIN EXTRAER {missing} bloques sql")
    tally = Tally()
    schema = schema_for(chapter)
    if schema is None:
        problems.insert(0, "el nombre del archivo debe empezar por el número del capítulo")
    else:
        try:
            with psycopg.connect(dsn, autocommit=True, connect_timeout=10) as conn:
                problems += run_chapter(conn, schema, stmts, tally)
        except psycopg.Error as error:
            problems.append(f"sin conexión a PostgreSQL: {first_line(error)}")
    ok = not problems
    unchecked = f", {tally.rows_unchecked} filas sin comprobar" if tally.rows_unchecked else ""
    result = "OK" if ok else "FALLO"
    sys.stdout.write(
        f"== {chapter.name}: {blocks} bloques, {tally.rows_checked} filas comprobadas{unchecked}"
        f" -> {result}\n"
    )
    for problem in problems:
        sys.stdout.write(f"   {problem}\n")
    return ok


def main(argv: list[str]) -> int:
    if not argv:
        sys.stderr.write(USAGE)
        return 2
    dsn = os.environ.get("LIBRO_PG_DSN", DEFAULT_DSN)
    results = [check_chapter(dsn, Path(name)) for name in argv]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
