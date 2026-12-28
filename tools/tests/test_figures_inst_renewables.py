from figures.inst_model_renewables import (
    ExportLoop,
    balance,
    export_time,
    export_trace,
    july_load,
    july_pv,
)
from figures.inst_renewables import (
    CELLS,
    FEED,
    PANEL_H,
    STATION_H,
    battery,
    current_sensor,
    ev_station,
    fill_between,
    house_panel,
    pv_array,
    service_entrance,
)
from figures.inst_symbols import CT_RADIUS, LEAD
from figures.plot_axes import Plot
from figures.style import BLUE_BG, Tone
from figures.svg import Canvas
from grid_svg import elements, points, texts


def test_july_balance_matches_chapter_22() -> None:
    day = balance(july_load, july_pv)
    assert (round(day.self_consumed, 1), round(day.exported, 1), round(day.imported, 1)) == (
        11.7, 21.7, 9.3,
    )


def test_export_limit_fast_and_slow_loops_match_chapter_22() -> None:
    assert export_time(export_trace(ExportLoop())) == 0.6
    assert export_time(export_trace(ExportLoop(gain=0.05))) == 2.45


def test_pv_array_and_battery_hang_from_their_point_with_labels() -> None:
    c = Canvas(200, 200)
    assert pv_array(c, 50, 10, "FV") == (50, 10)
    assert battery(c, 150, 10, "batería") == (150, 10)
    rects = elements(c, "rect")
    assert float(rects[0].get("height", "0")) == PANEL_H
    assert texts(c) == ["FV", "+", "batería"]
    assert len(elements(c, "line")) + len(elements(c, "polyline")) >= 2 * CELLS


def test_ev_station_sensor_and_service_entrance_return_their_exits() -> None:
    c = Canvas(300, 400)
    assert ev_station(c, 50, 10, "C13") == (50, 10 + LEAD + STATION_H)
    assert current_sensor(c, 100, 50, "sonda") == (100 + CT_RADIUS, 50)
    assert current_sensor(c, 100, 80, right=False) == (100 - CT_RADIUS, 80)
    entrance = service_entrance(c, 200, 40, meter="kWh", di="DI", iga="IGA", sensor="TI")
    x, y = entrance.out
    assert x == 200 and y > 40 + 2 * FEED
    assert 40 < entrance.fuse_bottom < entrance.sensor_y < y
    assert {"SAVE", "C13", "sonda", "DI", "IGA", "TI"} <= set(texts(c))
    assert "CPM: fusibles 63 A" in texts(c)


def test_service_entrance_labels_other_fuses() -> None:
    c = Canvas(300, 400)
    service_entrance(c, 100, 40, meter="kWh", di="DI", iga="IGA", fuse_rating=100)
    assert "CPM: fusibles 100 A" in texts(c) and "CPM: fusibles 63 A" not in texts(c)


def test_fill_between_closes_the_polygon_on_the_lower_curve() -> None:
    c = Canvas(300, 200)
    ax = Plot(20, 10, 260, 160, (0, 10), (0, 10))
    fill_between(c, ax, [0, 5, 10], lambda x: 1.0, lambda x: x, Tone(BLUE_BG, BLUE_BG))
    poly = points(elements(c, "polygon")[-1])
    assert len(poly) == 6
    assert poly[0] == poly[-1] == ax.px(0, 1.0)


def test_house_panel_hangs_one_rcd_per_group_with_its_circuits() -> None:
    c = Canvas(400, 300)
    house_panel(c, 50, (70, 210), 200)
    assert len(elements(c, "ellipse")) == 2
    assert {"ID1 40 A 30 mA", "ID2 40 A 30 mA", "C1 a C5", "C6 a C10"} <= set(texts(c))


def test_fill_between_clips_to_the_vertical_range() -> None:
    c = Canvas(300, 200)
    ax = Plot(20, 10, 260, 160, (0, 10), (0, 10))
    fill_between(c, ax, [0, 10], lambda x: 0.0, lambda x: 20.0, Tone(BLUE_BG, BLUE_BG))
    assert min(y for _, y in points(elements(c, "polygon")[-1])) == ax.top
