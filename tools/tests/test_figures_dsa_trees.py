"""Tests de las piezas de árboles de *Estructuras de datos y algoritmos*."""

from figures.dsa_trees import (
    KEY_H,
    KEY_W,
    KeyNode,
    draw_multiway,
    multiway_layout,
    multiway_size,
    subtree,
    view_title,
)
from figures.svg import Canvas


def small() -> KeyNode:
    return KeyNode(["5"], [KeyNode(["1", "3"]), KeyNode(["7", "8", "9"])])


def test_leaves_use_their_width_and_parent_is_centred() -> None:
    items = multiway_layout(small(), node_gap=10)
    by_keys = {tuple(p.node.keys): p for p in items}
    left, right, root = by_keys[("1", "3")], by_keys[("7", "8", "9")], by_keys[("5",)]
    assert left.x == 0
    assert right.x == 2 * KEY_W + 10
    centre_left = left.x + KEY_W
    centre_right = right.x + 1.5 * KEY_W
    assert root.x + KEY_W / 2 == (centre_left + centre_right) / 2
    assert (left.slot, right.slot) == (0, 1)
    assert left.parent is not None
    assert left.parent.node is root.node


def test_size_includes_widest_level() -> None:
    width, height = multiway_size(small(), node_gap=10, level_gap=50)
    assert width == 5 * KEY_W + 10
    assert height == 50 + KEY_H


def test_layout_never_goes_negative() -> None:
    wide_root = KeyNode(["a", "b", "c", "d", "e", "f"], [KeyNode(["x"]) for _ in range(7)])
    assert min(p.x for p in multiway_layout(wide_root)) == 0


def test_draw_multiway_and_subtree_render() -> None:
    canvas = Canvas(300, 200)
    draw_multiway(canvas, small(), 10, 10)
    subtree(canvas, 150, 150, "T1")
    svg = canvas.render()
    assert svg.count("<rect") == 3
    assert ">9<" in svg
    assert ">T1<" in svg
    assert "<polygon" in svg


def test_view_title_is_centred() -> None:
    canvas = Canvas(100, 50)
    view_title(canvas, 50, 10, "antes")
    assert 'text-anchor="middle"' in canvas.parts[0]
