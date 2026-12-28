import itertools

import pytest
from figures.grid_model_feeder import NODES
from figures.grid_oneline import GROUND_WIDTHS
from figures.grid_renewables import (
    NODE_STEP,
    PLATE_HALF,
    ShadeRangeError,
    capacitor_bank,
    capacitor_extra,
    pv_extra,
    reference_feeder,
    shade,
)
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, YEL_BG
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_shade_covers_the_interval_and_rejects_empty_ones() -> None:
    c = Canvas(400, 300)
    ax = Plot(50, 20, 300, 200, (0.0, 24.0), (0.0, 1.0))
    shade(c, ax, 7.0, 20.0, "sol", warm=True)
    rect = elements(c, "rect")[0]
    assert number(rect, "x") == pytest.approx(ax.x(7.0))
    assert number(rect, "width") == pytest.approx(ax.x(20.0) - ax.x(7.0))
    assert rect.get("fill") == YEL_BG
    assert "sol" in texts(c)
    c2 = Canvas(400, 300)
    shade(c2, ax, 1.0, 2.0)
    assert elements(c2, "rect")[0].get("fill") == BLUE_BG
    with pytest.raises(ShadeRangeError):
        shade(c, ax, 5.0, 5.0)


def test_capacitor_bank_hangs_two_plates_and_a_ground_from_its_point() -> None:
    c = Canvas(200, 200)
    capacitor_bank(c, 100, 20, "4 Mvar")
    assert "4 Mvar" in texts(c)
    lead, plate1, plate2, down, *bars = [points(e) for e in elements(c, "polyline")]
    assert lead[0] == (100, 20)
    assert plate1[1][0] - plate1[0][0] == plate2[1][0] - plate2[0][0] == 2 * PLATE_HALF
    assert len(bars) == len(GROUND_WIDTHS)
    assert bars[0][0][1] == down[-1][1]


def test_reference_feeder_places_seven_buses_and_its_extras() -> None:
    c = Canvas(640, 540)
    feeder = reference_feeder(
        c, 300, 10, extras={0: capacitor_extra("4 Mvar"), 6: pv_extra("FV")},
        notes={3: "R2"}, accent=frozenset({6}),
    )
    assert sorted(feeder.buses) == list(range(NODES))
    ys = [feeder.buses[k][1] for k in range(NODES)]
    assert all(b - a == pytest.approx(NODE_STEP) for a, b in itertools.pairwise(ys))
    found = texts(c)
    assert {"B0", "B6", "4 Mvar", "FV", "R2", "red de 132 kV", "132/20 kV, 40 MVA"} <= set(found)
    assert any(p.get("stroke") == BLUE for p in elements(c, "polyline"))
