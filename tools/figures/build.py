"""Regenera las figuras SVG de los libros a partir de sus fuentes en Python.

Cada `books/<libro>/figures/src/<nombre>.py` define `draw() -> str`, que devuelve el SVG, y este
programa lo escribe en `books/<libro>/figures/<nombre>.svg`.

Uso: python tools/figures/build.py [--check] [libro …]
  --check  no escribe nada: termina con código 1 si algún SVG no coincide con su fuente.
"""

import importlib.util
import sys
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ROOT / "books"
TOOLS = ROOT / "tools"
SOURCE_DIR = Path("figures") / "src"


class FigureError(Exception):
    """Una fuente de figura que no se puede ejecutar o no devuelve un SVG."""


def find_sources(books_dir: Path, books: Sequence[str] = ()) -> list[Path]:
    selected = books or sorted(p.name for p in books_dir.iterdir() if p.is_dir())
    return [
        source
        for book in selected
        for source in sorted((books_dir / book / SOURCE_DIR).glob("*.py"))
    ]


def check_unique_names(sources: Sequence[Path]) -> None:
    """mypy comprueba todas las fuentes juntas y no admite dos módulos con el mismo nombre."""
    seen: dict[str, Path] = {}
    for source in sources:
        if source.stem in seen:
            msg = f"{source}: ya hay una figura con ese nombre en {seen[source.stem]}; renómbrala"
            raise FigureError(msg)
        seen[source.stem] = source


def load_draw(source: Path) -> Callable[[], object]:
    book = source.parts[-4]
    name = "figura_" + "".join(c if c.isalnum() else "_" for c in f"{book}_{source.stem}")
    spec = importlib.util.spec_from_file_location(name, source)
    if spec is None or spec.loader is None:
        msg = f"{source}: no se puede cargar"
        raise FigureError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    draw: object = getattr(module, "draw", None)
    if not callable(draw):
        msg = f"{source}: tiene que definir una función draw() -> str"
        raise FigureError(msg)
    return draw


def render(source: Path) -> str:
    try:
        svg = load_draw(source)()
    except FigureError:
        raise
    except Exception as error:
        msg = f"{source}: ha fallado al generar la figura"
        raise FigureError(msg) from error
    if not isinstance(svg, str) or not svg.lstrip().startswith("<svg") or "viewBox=" not in svg:
        msg = f"{source}: draw() tiene que devolver un SVG con viewBox"
        raise FigureError(msg)
    return svg


def target_of(source: Path) -> Path:
    return source.parent.parent / f"{source.stem}.svg"


def build(sources: Sequence[Path], *, check: bool) -> list[Path]:
    """Genera cada figura; devuelve las que han cambiado (o cambiarían, con `check`)."""
    changed: list[Path] = []
    for source in sources:
        svg = render(source)
        target = target_of(source)
        if target.exists() and target.read_text(encoding="utf-8") == svg:
            continue
        changed.append(target)
        if not check:
            target.write_text(svg, encoding="utf-8")
    return changed


def main(argv: Sequence[str]) -> int:
    check = "--check" in argv
    books = [arg for arg in argv if arg != "--check"]
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    try:
        check_unique_names(find_sources(BOOKS))
        sources = find_sources(BOOKS, books)
        changed = build(sources, check=check)
    except FigureError as error:
        sys.stderr.write("".join(traceback.format_exception(error)))
        return 1
    verb = "desactualizada" if check else "regenerada"
    for target in changed:
        sys.stdout.write(f"{verb}: {target.relative_to(ROOT)}\n")
    sys.stdout.write(f"{len(sources)} figuras, {len(changed)} {verb}s\n")
    return 1 if check and changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
