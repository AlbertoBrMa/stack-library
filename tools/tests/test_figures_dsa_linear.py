"""Tests de las piezas de listas enlazadas y tablas de *Estructuras de datos y algoritmos*."""

from figures.dsa_linear import (
    LINK_GAP,
    NODE_H,
    POINTER_W,
    VALUE_W,
    chained_table,
    linked_list,
    list_node,
    node_width,
    part_label,
    wrap_depth,
)
from figures.svg import Canvas


def count(canvas: Canvas, tag: str) -> int:
    return sum(part.startswith(f"<{tag} ") for part in canvas.parts)


def test_node_width() -> None:
    assert node_width() == VALUE_W + POINTER_W
    assert node_width(doubly=True) == VALUE_W + 2 * POINTER_W
    assert node_width(value_w=60) == 60 + POINTER_W


def test_list_node_draws_value() -> None:
    canvas = Canvas(200, 100)
    assert list_node(canvas, 0, 0, "42", doubly=True) == node_width(doubly=True)
    assert any(">42</text>" in part for part in canvas.parts)


def test_singly_list_width_and_terminator() -> None:
    canvas = Canvas(600, 100)
    width = linked_list(canvas, 10, 10, ["3", "8", "1"], terminator="")
    assert width == 3 * node_width() + 2 * LINK_GAP
    assert count(canvas, "rect") == 3
    # Dos enlaces con su punta y ningún puntero que salga del último nodo.
    assert count(canvas, "polygon") == 2
    with_none = Canvas(600, 100)
    assert linked_list(with_none, 10, 10, ["3"]) > node_width() + LINK_GAP
    assert any(">None</text>" in part for part in with_none.parts)


def test_doubly_sentinel_closes_the_circle() -> None:
    canvas = Canvas(700, 200)
    width = linked_list(canvas, 60, 60, ["a", "b"], doubly=True, sentinel=True)
    step = node_width(doubly=True) + LINK_GAP
    assert width == 2 * step + node_width(doubly=True)
    assert count(canvas, "rect") == 3
    # Dos flechas por enlace (siguiente y anterior) más las dos que cierran el círculo.
    assert count(canvas, "polygon") == 2 * 2 + 2
    assert any('stroke-dasharray' in part for part in canvas.parts if part.startswith("<rect"))
    assert wrap_depth(sentinel=True, doubly=True) > 0
    assert wrap_depth(sentinel=False, doubly=True) == 0


def test_chained_table_size() -> None:
    canvas = Canvas(600, 400)
    width, height = chained_table(canvas, 40, 10, [["16", "40"], [], ["9"]])
    assert height == 3 * NODE_H + 2 * 8
    assert width > 2 * node_width()
    # Tres casillas y tres nodos.
    assert count(canvas, "rect") == 6
    assert any(">2</text>" in part for part in canvas.parts)


def test_doubly_without_sentinel_crosses_both_ends() -> None:
    canvas = Canvas(400, 100)
    width = linked_list(canvas, 10, 10, ["a", "b"], doubly=True)
    assert width == 2 * node_width(doubly=True) + LINK_GAP
    # Solo el siguiente del primero y el anterior del segundo tienen destino.
    assert count(canvas, "circle") == 2
    assert count(canvas, "polygon") == 2
    assert not any(">None</text>" in part for part in canvas.parts)
    # Cuatro separadores, dos enlaces y dos punteros tachados.
    assert count(canvas, "polyline") == 4 + 2 + 2
    single = Canvas(200, 100)
    linked_list(single, 10, 10, ["a"], doubly=True)
    assert count(single, "circle") == 0
    assert count(single, "polyline") == 2 + 2


def test_part_label_is_blue_and_bold() -> None:
    canvas = Canvas(100, 50)
    part_label(canvas, 10, 10, "cabeza")
    assert "600" in canvas.parts[0]
    assert 'text-anchor="start"' in canvas.parts[0]
