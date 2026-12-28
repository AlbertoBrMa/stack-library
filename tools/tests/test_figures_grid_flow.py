import pytest
from figures.grid_flow import (
    BARS,
    LINE_OFFSETS,
    NETWORK_HEIGHT,
    NETWORK_WIDTH,
    STUB,
    grouped_bars,
    legend,
    line_path,
    reference_network,
)
from figures.grid_model import REF_LINES, ref_line
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_every_line_starts_and_ends_on_its_bars() -> None:
    assert set(LINE_OFFSETS) == {line.name for line in REF_LINES}
    for name, (da, db) in LINE_OFFSETS.items():
        a, b = ref_line(name).start, ref_line(name).end
        path = line_path(name)
        assert path[0] == (BARS[a].x + da, BARS[a].y)
        assert path[-1] == (BARS[b].x + db, BARS[b].y)
        assert abs(path[1][1] - path[0][1]) == STUB
        for bar_name, offset in ((a, da), (b, db)):
            assert abs(offset) < BARS[bar_name].half, "la línea sale de dentro de la barra"


def test_the_network_fits_its_canvas_and_carries_its_labels() -> None:
    c = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(c, {"L12": "214 MW\n60 %"}, {"N2": "0,970"}, flows={"L12": 1})
    found = texts(c)
    assert {"214 MW", "60 %", "0,970", "N1", "N5", "G1", "G3", "T1", "C2"} <= set(found)
    for el in elements(c, "text"):
        assert 0 <= number(el, "x") <= NETWORK_WIDTH
        assert 0 <= number(el, "y") <= NETWORK_HEIGHT


def test_opened_lines_are_dashed_grey_and_without_flow_mark() -> None:
    c = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(c, flows={"L45": 1}, opened=frozenset({"L45"}))
    dashed = [p for p in elements(c, "polyline") if p.get("stroke-dasharray")]
    assert len(dashed) == 1 and dashed[0].get("stroke") == MUTE
    c2 = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(c2)
    arrows = len(elements(c, "polygon"))
    assert arrows == len(elements(c2, "polygon")), "sin punta en la línea abierta"


def test_flow_marks_point_along_the_flow() -> None:
    forward, backward = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT), Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(forward, flows={"L13": 1})
    reference_network(backward, flows={"L13": -1})
    a, b = line_path("L13")[1:3]
    for canvas, near in ((forward, a), (backward, b)):
        heads = [e for e in elements(canvas, "polygon")
                 if all(abs(y - a[1]) < 6 for _, y in points(e))]
        assert len(heads) == 1
        xs = [x for x, _ in points(heads[0])]
        assert min(abs(x - near[0]) for x in xs) < 25


def test_grouped_bars_hang_negative_values_below_zero() -> None:
    c = Canvas(300, 200)
    ax = Plot(40, 20, 200, 150, (-0.5, 1.5), (-10, 10))
    grouped_bars(c, ax, ["A", "B"], [(BLUE, [5, -5]), (YEL, [10, 0])])
    rects = elements(c, "rect")
    assert len(rects) == 4
    zero = ax.y(0)
    heights = [(number(r, "y"), number(r, "height")) for r in rects]
    assert heights[0] == pytest.approx((ax.y(5), zero - ax.y(5)), abs=0.01)
    assert heights[2] == pytest.approx((zero, ax.y(-5) - zero), abs=0.01)
    assert texts(c) == ["A", "B"]


def test_legend_writes_each_entry() -> None:
    c = Canvas(400, 40)
    legend(c, 10, 20, [(BLUE, "alterna"), (YEL, "continua")])
    assert texts(c) == ["alterna", "continua"]
