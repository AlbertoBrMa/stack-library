from figures.grid_basics import (
    BUSES,
    HEIGHT,
    LINE_PATHS,
    WIDTH,
    load_label,
    matrix_pattern,
    pattern_from_edges,
    reference_network,
)
from figures.grid_model import REF_LINES, REF_LOADS, ref_line
from figures.svg import Canvas
from grid_svg import texts


def test_reference_network_names_every_bus_and_line_with_its_length() -> None:
    c = Canvas(WIDTH, HEIGHT)
    reference_network(c)
    names = texts(c)
    for bus in BUSES:
        assert bus in names
    for line in REF_LINES:
        assert f"{line.name} · {line.km:g} km" in names
    assert "C2: 200 MW + 80 Mvar" in names and "C4: 150 + 50" in names


def test_every_line_path_runs_between_its_two_buses() -> None:
    assert set(LINE_PATHS) == {line.name for line in REF_LINES}
    for name, (path, _) in LINE_PATHS.items():
        line = ref_line(name)
        for (x, y), bus in ((path[0], line.start), (path[-1], line.end)):
            x1, x2, bus_y = BUSES[bus]
            assert x1 <= x <= x2 and y == bus_y


def test_zones_add_three_shaded_rectangles_and_drop_generator_labels() -> None:
    plain, zoned = Canvas(WIDTH, HEIGHT), Canvas(WIDTH, HEIGHT)
    reference_network(plain)
    reference_network(zoned, zones=True)
    assert zoned.render().count("stroke-dasharray") == plain.render().count("stroke-dasharray") + 3
    assert "G1 · 500 MVA" in texts(plain)
    assert "G1 · 500 MVA" not in texts(zoned)
    found = texts(zoned)
    assert any("Ib = 262,4 A, Zb = 484 Ω" in t for t in found)
    assert found.count("Ib = 2887 A, Zb = 4 Ω") == 2


def test_load_label_with_and_without_units() -> None:
    assert load_label(REF_LOADS[0], units=True) == "C2: 200 MW + 80 Mvar"
    assert load_label(REF_LOADS[2], units=False) == "C5: 100 + 40"


def test_everything_fits_in_the_canvas() -> None:
    for x1, x2, y in BUSES.values():
        assert 0 < x1 < x2 < WIDTH
        assert 0 < y < HEIGHT


def test_pattern_from_edges_is_symmetric_with_diagonal_and_fill() -> None:
    cells = pattern_from_edges(4, [(0, 1), (1, 2)], fill=[(0, 2)])
    assert [cells[k][k] for k in range(4)] == ["d"] * 4
    assert cells[0][1] == cells[1][0] == "x"
    assert cells[0][2] == cells[2][0] == "f"
    assert cells[0][3] == cells[3][0] == ""


def test_matrix_pattern_draws_one_cell_per_entry() -> None:
    c = Canvas(300, 300)
    cells = pattern_from_edges(3, [(0, 1)])
    corner = matrix_pattern(c, 40, 40, cells, ["a", "b", "c"], cell=20)
    assert corner == (100, 100)
    assert c.render().count("<rect") == 9
    assert texts(c).count("a") == 2
