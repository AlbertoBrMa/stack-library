"""Separa en sentencias los bloques ```sql de un capítulo y lee sus anotaciones.

Formato (ver tools/check_examples_sql.py):
  * Cada sentencia termina en `;` (fuera de cadenas, identificadores, comentarios y $$...$$).
  * `-- => a | b` justo debajo de una sentencia: una fila esperada por línea, en orden.
  * `-- error: SQLSTATE 23505` justo encima de una sentencia: debe fallar con ese código.
Errores de escritura del libro (se devuelven como problemas): `-- =>` sin sentencia justo encima,
`-- error:` sin sentencia justo debajo, anotación mal escrita y consulta con filas comprobadas
sin ORDER BY de nivel superior (el orden no está garantizado).
"""

import re
from dataclasses import dataclass

SQL_BLOCK = re.compile(r"^```sql\n(.*?)^```", re.S | re.M)
SQL_FENCE = re.compile(r"^```sql\b", re.M)
ROW = re.compile(r"^--\s*=>(.*)$")
ERROR = re.compile(r"^--\s*error:\s*SQLSTATE\s+([0-9A-Z]{5})\s*$")
ERROR_LIKE = re.compile(r"^--\s*error:")
SPECIAL = re.compile(r"--|/\*|'|\"|\$(?:[A-Za-z_]\w*)?\$|;")
NOISE = re.compile(r"--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'|\"[^\"]*\"|\$(\w*)\$.*?\$\1\$", re.S)
SELECTISH = re.compile(r"(with|select|values|table)\b", re.I)
WRITES = re.compile(r"\b(insert|update|delete|merge)\b", re.I)
ORDER_BY = re.compile(r"\border\s+by\b", re.I)


@dataclass
class Stmt:
    block: int
    line: int
    sql: str
    rows: list[str] | None = None
    sqlstate: str | None = None


@dataclass
class _Lex:
    mode: str = "top"  # top, str, ident, block o dollar
    closer: str = ""


def _close_quote(line: str, pos: int, lex: _Lex, cur: list[str]) -> int:
    """Avanza hasta el cierre de la cadena, identificador, comentario o $$ abierto."""
    end = line.find(lex.closer, pos)
    if end < 0:
        cur.append(line[pos:])
        return len(line)
    stop = end + len(lex.closer)
    cur.append(line[pos:stop])
    if lex.mode in ("str", "ident") and line.startswith(lex.closer, stop):
        cur.append(lex.closer)  # comilla doblada: sigue dentro
        return stop + len(lex.closer)
    lex.mode = "top"
    return stop


def _scan(line: str, lex: _Lex) -> list[tuple[str, bool, bool]]:
    """Trocea una línea en (texto, tiene código, termina sentencia) según el estado del lexer."""
    pieces: list[tuple[str, bool, bool]] = []
    cur: list[str] = []
    has = False
    pos = 0
    while pos < len(line):
        if lex.mode != "top":
            pos = _close_quote(line, pos, lex, cur)
            continue
        found = SPECIAL.search(line, pos)
        chunk = line[pos : found.start() if found else len(line)]
        has = has or bool(chunk.strip())
        cur.append(chunk)
        if found is None:
            break
        symbol = found.group()
        pos = found.end()
        if symbol == "--":
            cur.append(line[found.start() :])
            break
        cur.append(symbol)
        if symbol == ";":
            pieces.append(("".join(cur), has, True))
            cur, has = [], False
        elif symbol == "/*":
            lex.mode, lex.closer = "block", "*/"
        elif symbol in ("'", '"'):
            lex.mode, lex.closer, has = ("str" if symbol == "'" else "ident"), symbol, True
        else:
            lex.mode, lex.closer, has = "dollar", symbol, True
    if cur:
        pieces.append(("".join(cur), has, False))
    return pieces


def _flat_code(sql: str) -> str:
    """Código de la sentencia sin comentarios ni literales; lo de entre paréntesis, en blanco."""
    code = NOISE.sub(" ", sql)
    out: list[str] = []
    depth = 0
    for char in code:
        if char == "(":
            depth += 1
        out.append(" " if depth else char)
        if char == ")":
            depth -= 1
    return "".join(out)


def missing_order_by(sql: str) -> bool:
    """True si la consulta (no una escritura) no tiene ORDER BY de nivel superior."""
    flat = _flat_code(sql)
    selects = SELECTISH.match(flat.lstrip()) is not None
    return selects and WRITES.search(flat) is None and ORDER_BY.search(flat) is None


class _BlockParser:
    def __init__(self, number: int) -> None:
        self.number = number
        self.lex = _Lex()
        self.stmts: list[Stmt] = []
        self.problems: list[str] = []
        self.buf: list[str] = []
        self.has_code = False
        self.start = 0
        self.end = 0
        self.last: Stmt | None = None
        self.last_end = -10
        self.error: tuple[str, int] | None = None

    def problem(self, line: int, text: str) -> None:
        self.problems.append(f"bloque {self.number}, línea {line}: {text}")

    def feed(self, line: str, lineno: int) -> None:
        if self.lex.mode == "top" and (row := ROW.match(line)):
            self._row(row, lineno)
        elif self.lex.mode == "top" and ERROR_LIKE.match(line):
            self._error(line, lineno)
        else:
            for text, has, ends in _scan(line, self.lex):
                if has:
                    self.start = self.start if self.has_code else lineno
                    self.has_code = True
                    self.end = lineno
                self.buf.append(text)
                if ends:
                    self._close(lineno)

    def finish(self) -> tuple[list[Stmt], list[str]]:
        if self.has_code:
            self._close(self.end)
        if self.error is not None:
            self.problem(self.error[1], "-- error: sin sentencia debajo")
        for stmt in self.stmts:
            if stmt.rows is not None and missing_order_by(stmt.sql):
                self.problem(stmt.line, "consulta con filas comprobadas sin ORDER BY")
        return self.stmts, self.problems

    def _reset(self) -> None:
        self.buf, self.has_code = [], False

    def _close(self, end: int) -> None:
        """Cierra la sentencia acumulada, que termina en la línea `end`."""
        if not self.has_code:
            self._reset()
            return
        stmt = Stmt(self.number, self.start, "\n".join(self.buf))
        if self.error is not None:
            code, error_line = self.error
            self.error = None
            if self.start == error_line + 1:
                stmt.sqlstate = code
            else:
                self.problem(error_line, "-- error: no va justo encima de su sentencia")
        self.stmts.append(stmt)
        self.last, self.last_end = stmt, end
        self._reset()

    def _row(self, match: re.Match[str], lineno: int) -> None:
        if self.has_code:
            self._close(self.end)
        last = self.last
        if last is None or last.sqlstate is not None or lineno != self.last_end + 1:
            self.problem(lineno, "-- => sin sentencia justo encima")
            return
        if last.rows is None:
            last.rows = []
        last.rows.append(match.group(1).strip())
        self.last_end = lineno

    def _error(self, line: str, lineno: int) -> None:
        match = ERROR.match(line)
        if self.has_code:
            self._close(self.end)
        if match is None:
            self.problem(lineno, "-- error: mal escrito; usa '-- error: SQLSTATE xxxxx'")
        elif self.error is not None:
            self.problem(lineno, "-- error: dos anotaciones seguidas sin sentencia")
        else:
            self.error = (match.group(1), lineno)


def parse_chapter(markdown: str) -> tuple[list[Stmt], list[str]]:
    """Devuelve las sentencias de todos los bloques ```sql, en orden, y los errores de escritura."""
    stmts: list[Stmt] = []
    problems: list[str] = []
    for number, match in enumerate(SQL_BLOCK.finditer(markdown), start=1):
        first = markdown.count("\n", 0, match.start(1)) + 1
        parser = _BlockParser(number)
        for offset, line in enumerate(match.group(1).split("\n")):
            parser.feed(line, first + offset)
        block_stmts, block_problems = parser.finish()
        stmts += block_stmts
        problems += block_problems
    return stmts, problems
