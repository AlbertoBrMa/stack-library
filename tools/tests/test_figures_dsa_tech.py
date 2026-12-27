"""Tests de las piezas de figuras de la parte de técnicas de *Estructuras de datos y algoritmos*."""

import itertools

from figures.dsa_tech import dp_table, edit_graph, frontier, myers_levels, myers_path, skip_list
from figures.svg import Canvas

A, B = "ABCABBA", "CBABAC"


def test_myers_path_is_the_paper_example() -> None:
    assert myers_path(A, B) == [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (5, 4), (6, 4), (7, 5),
                                (7, 6)]


def test_myers_path_steps_are_unit_or_free_diagonals() -> None:
    path = myers_path("kitten", "sitting")
    cost = 0
    for (x1, y1), (x2, y2) in itertools.pairwise(path):
        dx, dy = x2 - x1, y2 - y1
        assert dx >= 0 and dy >= 0
        if dx != dy:
            assert dx + dy == 1
            cost += 1
        else:
            assert "kitten"[x1:x2] == "sitting"[y1:y2]
    assert path[0] == (0, 0) and path[-1] == (6, 7)
    assert cost == 5


def test_frontiers_stop_at_the_goal() -> None:
    levels = myers_levels(A, B)
    assert len(levels) == 6
    assert frontier(levels, 0) == {0: 0}
    assert frontier(levels, 3) == {-3: 3, -1: 4, 1: 5, 3: 5}
    assert frontier(levels, 5) == {-5: 3, -3: 4, -1: 5, 1: 7}


def test_identical_sequences_need_no_levels() -> None:
    assert myers_path("abc", "abc") == [(0, 0), (3, 3)]
    assert myers_levels("", "") == [{1: 0, 0: 0}]


def test_drawings_render() -> None:
    canvas = Canvas(600, 600)
    width, height = dp_table(canvas, 40, 40, ["0", "1"], ["a", "b", "c"],
                             [["0", "1", "2"], ["1", "0", "1"]], highlight={(1, 1)})
    assert (width, height) == (102, 56)
    grid = edit_graph(canvas, 40, 200, A, B, step=30, path=myers_path(A, B))
    assert grid.at(7, 6) == (250, 380)
    assert skip_list(canvas, 20, 450, [3, 7, 12], [1, 2, 1], search=[(-1, 2), (1, 2), (1, 1)]) == 60
    svg = canvas.render()
    assert svg.count("<circle") == 8 * 7
    assert "cabeza" in svg
