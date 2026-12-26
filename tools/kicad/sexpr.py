"""S-expressions de KiCad: leer, recorrer y volcar.

Un nodo es un átomo (`str`, tal como aparece en el fichero: las cadenas conservan sus comillas)
o una lista de nodos. `dump` escribe con el sangrado de KiCad: una lista que solo tiene átomos va en
una línea; si tiene sublistas, cada una va en su línea, un tabulador más adentro.
"""

import re
from collections.abc import Iterator

type Node = str | list[Node]

TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')
STRAY = re.compile(r'[^\s()]')
ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n"}
UNESCAPES = {"\\": "\\", '"': '"', "n": "\n", "t": "\t", "r": "\r"}
DECIMALS = 6


class SexprError(ValueError):
    """Texto que no es una S-expression bien formada."""


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    position = 0
    for match in TOKEN.finditer(text):
        gap = text[position:match.start()]
        if STRAY.search(gap):
            msg = f"carácter inesperado cerca de la posición {position}: {gap.strip()[:20]!r}"
            raise SexprError(msg)
        tokens.append(match.group())
        position = match.end()
    if STRAY.search(text[position:]):
        msg = f"texto sin cerrar cerca de la posición {position}"
        raise SexprError(msg)
    return tokens


def parse(text: str) -> list[Node]:
    """Lee una sola expresión de nivel superior (una lista)."""
    tokens = tokenize(text)
    if not tokens or tokens[0] != "(":
        msg = "una S-expression de KiCad empieza por «(»"
        raise SexprError(msg)
    stack: list[list[Node]] = [[]]
    for piece in tokens:
        if piece == "(":
            stack.append([])
        elif piece == ")":
            if len(stack) == 1:
                msg = "sobra un «)»"
                raise SexprError(msg)
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(piece)
    if len(stack) != 1 or len(stack[0]) != 1 or not isinstance(stack[0][0], list):
        msg = "falta un «)» o hay más de una expresión"
        raise SexprError(msg)
    return stack[0][0]


def dump(node: Node, depth: int = 0) -> str:
    if isinstance(node, str):
        return node
    atoms = [child for child in node if isinstance(child, str)]
    lists = [child for child in node if isinstance(child, list)]
    if not lists:
        return "(" + " ".join(atoms) + ")"
    inner = "\t" * (depth + 1)
    head = "(" + " ".join(atoms)
    body = "".join(f"\n{inner}{dump(child, depth + 1)}" for child in lists)
    return f"{head}{body}\n{chr(9) * depth})"


def q(text: str) -> str:
    """Cadena entre comillas, con los escapes de KiCad."""
    return '"' + "".join(ESCAPES.get(c, c) for c in text) + '"'


def unq(text: str) -> str:
    """El texto de un átomo: sin comillas ni escapes si es una cadena; tal cual si no."""
    if len(text) < 2 or not text.startswith('"'):  # noqa: PLR2004 - las dos comillas
        return text
    body, out, i = text[1:-1], [], 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            out.append(UNESCAPES.get(body[i + 1], body[i + 1]))
            i += 2
        else:
            out.append(body[i])
            i += 1
    return "".join(out)


def num(value: float) -> str:
    """Número como lo escribe KiCad: sin ceros de sobra ni «-0»."""
    text = f"{round(value, DECIMALS):.{DECIMALS}f}".rstrip("0").rstrip(".")
    return "0" if text in {"-0", ""} else text


def head(node: Node) -> str | None:
    if isinstance(node, list) and node and isinstance(node[0], str):
        return node[0]
    return None


def children(node: Node, name: str) -> Iterator[list[Node]]:
    """Las sublistas directas de `node` que empiezan por `name`."""
    if isinstance(node, list):
        for child in node:
            if isinstance(child, list) and head(child) == name:
                yield child


def first(node: Node, name: str) -> list[Node] | None:
    return next(children(node, name), None)


def walk(node: Node, name: str) -> Iterator[list[Node]]:
    """Las sublistas que empiezan por `name`, a cualquier profundidad (sin entrar en ellas)."""
    if not isinstance(node, list):
        return
    for child in node:
        if isinstance(child, list):
            if head(child) == name:
                yield child
            else:
                yield from walk(child, name)


def atom(node: list[Node], index: int = 1) -> str:
    """El átomo en la posición `index`, sin comillas; error claro si no existe."""
    item = node[index] if index < len(node) else None
    if not isinstance(item, str):
        msg = f"se esperaba un átomo en la posición {index} de ({head(node)} …)"
        raise SexprError(msg)
    return unq(item)


def value(node: Node, name: str, default: str | None = None) -> str | None:
    """El primer átomo de la sublista `name` (`(name valor)`), sin comillas."""
    found = first(node, name)
    return atom(found) if found is not None and len(found) > 1 else default


def floats(node: list[Node], start: int = 1) -> list[float]:
    return [float(item) for item in node[start:] if isinstance(item, str)]


def at_of(node: Node) -> tuple[float, float, float]:
    """Posición y ángulo de la sublista `(at x y [ángulo])`; (0, 0, 0) si no tiene."""
    found = first(node, "at")
    if found is None:
        return (0.0, 0.0, 0.0)
    numbers = [*floats(found), 0.0]
    return (numbers[0], numbers[1], numbers[2])
