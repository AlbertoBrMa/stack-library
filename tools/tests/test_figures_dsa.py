"""Tests de las piezas de figuras de *Estructuras de datos y algoritmos*."""

from figures.dsa import (
    ARRAY_LABEL_GAP,
    CELL_H,
    HIGHLIGHT,
    POINTER_LEN,
    Edge,
    Node,
    array_row,
    draw_graph,
    draw_tree,
    label,
    tree_layout,
    tree_size,
)
from figures.svg import Canvas


def tagged(canvas: Canvas, tag: str) -> list[str]:
    return [part for part in canvas.parts if part.startswith(f"<{tag} ")]


def points(polyline: str) -> list[str]:
    return polyline.split('points="')[1].split('"')[0].split()


def balanced() -> Node:
    return Node("4", [Node("2", [Node("1"), Node("3")]), Node("6", [Node("5"), Node("7")])])


def test_parent_centred_over_children() -> None:
    items = {p.node.label: p for p in tree_layout(balanced())}
    assert items["2"].x == (items["1"].x + items["3"].x) / 2
    assert items["4"].x == (items["2"].x + items["6"].x) / 2
    assert items["1"].x == 0


def test_parents_come_first_and_link() -> None:
    items = tree_layout(balanced())
    assert items[0].node.label == "4"
    assert items[0].parent is None
    by_label = {p.node.label: p for p in items}
    assert by_label["5"].parent is by_label["6"]


def test_missing_child_keeps_side() -> None:
    root = Node("8", [None, Node("9")])
    items = {p.node.label: p for p in tree_layout(root)}
    assert items["9"].x > items["8"].x
    assert len(items) == 2


def test_tree_size() -> None:
    width, height = tree_size(balanced(), leaf_gap=10, level_gap=20)
    assert (width, height) == (30, 40)


def test_draw_tree_and_graph_render() -> None:
    canvas = Canvas(300, 200)
    draw_tree(canvas, balanced(), 20, 20)
    draw_graph(canvas, {"A": (20, 150), "B": (120, 150)}, [Edge("A", "B", "7", directed=True)])
    svg = canvas.render()
    assert svg.count("<circle") == 9
    assert ">7<" in svg


def test_array_row_width_and_pointer() -> None:
    canvas = Canvas(300, 100)
    width = array_row(canvas, 10, 40, ["3", "1", "4"], pointers={1: "i"})
    assert width == 120
    assert ">i<" in canvas.render()


def test_array_row_pointer_below_and_tones() -> None:
    canvas = Canvas(300, 200)
    array_row(canvas, 10, 40, ["3", "1", "4"], pointers={2: "j"}, below=True, tones={0: HIGHLIGHT})
    rects = tagged(canvas, "rect")
    assert f'fill="{HIGHLIGHT.fill}"' in rects[0]
    assert f'fill="{HIGHLIGHT.fill}"' not in rects[1]
    texts = tagged(canvas, "text")
    pointer = next(t for t in texts if ">j<" in t)
    assert f'y="{40 + CELL_H + POINTER_LEN + ARRAY_LABEL_GAP}"' in pointer
    # Con los punteros debajo, los índices siguen encima de las casillas.
    index = next(t for t in texts if ">0<" in t)
    assert f'y="{40 - ARRAY_LABEL_GAP}"' in index


def test_draw_graph_bend_and_undirected() -> None:
    nodes = {"A": (20, 100), "B": (220, 100)}
    straight = Canvas(300, 200)
    draw_graph(straight, nodes, [Edge("A", "B")])
    assert not tagged(straight, "polygon")
    assert points(tagged(straight, "polyline")[0]) == ["37,100", "203,100"]
    bent = Canvas(300, 200)
    draw_graph(bent, nodes, [Edge("A", "B", "5", bend=30, directed=True)])
    line = points(tagged(bent, "polyline")[0])
    assert len(line) == 3
    assert line[1] == "120,130"
    assert len(tagged(bent, "polygon")) == 1
    weight = next(t for t in tagged(bent, "text") if ">5<" in t)
    assert 'y="130"' in weight


def test_draw_tree_edge_labels_point_outwards() -> None:
    root = Node("r", [Node("a", edge_label="0"), Node("b", edge_label="1")])
    canvas = Canvas(200, 150)
    draw_tree(canvas, root, 20, 20)
    texts = tagged(canvas, "text")
    left = next(t for t in texts if ">0<" in t)
    right = next(t for t in texts if ">1<" in t)
    assert 'text-anchor="end"' in left
    assert 'text-anchor="start"' in right


def test_label_defaults() -> None:
    canvas = Canvas(100, 50)
    label(canvas, 10, 10, "hola")
    label(canvas, 10, 30, "adiós", anchor="start", weight="600")
    first, second = tagged(canvas, "text")
    assert 'text-anchor="middle"' in first
    assert 'text-anchor="start"' in second
    assert "600" in second
