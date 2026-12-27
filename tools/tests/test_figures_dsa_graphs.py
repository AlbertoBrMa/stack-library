"""Tests de las piezas de figuras de la parte de grafos (cuadrículas)."""

from figures.dsa_graphs import WALL, cell_center, cell_grid
from figures.svg import Canvas


def test_cell_center() -> None:
    assert cell_center(10, 20, 0, 0, cell=30) == (25, 35)
    assert cell_center(10, 20, 2, 1, cell=30) == (55, 95)


def test_grid_size_counts_widest_row() -> None:
    canvas = Canvas(200, 200)
    size = cell_grid(canvas, 0, 0, [["a", "b", "c"], ["d"]], cell=20)
    assert size == (60, 40)
    # Seis casillas aunque la segunda fila venga corta.
    assert canvas.render().count("<rect") == 6


def test_grid_labels_and_tones() -> None:
    canvas = Canvas(200, 200)
    cell_grid(canvas, 30, 30, [["1", ""], ["", "0"]], tones={(0, 1): WALL},
              row_labels=["A", "B"], col_labels=["A", "B"])
    svg = canvas.render()
    assert svg.count(">A<") == 2
    assert WALL.fill in svg
    # Las casillas vacías no llevan texto: dos valores y cuatro rótulos.
    assert svg.count("<text") == 6


def test_empty_grid() -> None:
    assert cell_grid(Canvas(10, 10), 0, 0, []) == (0.0, 0.0)
