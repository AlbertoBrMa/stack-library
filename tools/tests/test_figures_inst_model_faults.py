import pytest
from figures.inst_model_common import ik_phase_neutral
from figures.inst_model_faults import (
    Z_CPM,
    board_loop,
    circuit_end,
    copper,
    copper_loop,
    max_length,
    shop_board_ik1,
    shop_board_ik3,
)
from figures.inst_model_supply import SOURCE_LOOP


def test_loop_reproduces_chapter_3_and_pandapower() -> None:
    assert ik_phase_neutral(SOURCE_LOOP["max"], "max") == pytest.approx(20122, abs=2)
    assert ik_phase_neutral(Z_CPM["max"], "max") == pytest.approx(3402, abs=1)
    assert ik_phase_neutral(board_loop("max"), "max") == pytest.approx(2118, abs=1)
    assert ik_phase_neutral(board_loop("min"), "min") == pytest.approx(1477, abs=1)


def test_cpm_loop_matches_the_rounded_values_the_chapters_copy() -> None:
    assert Z_CPM["max"] == pytest.approx(complex(0.06340, 0.03945), abs=1e-5)
    assert Z_CPM["min"] == pytest.approx(complex(0.08039, 0.03925), abs=1e-5)


def test_every_house_circuit_trips_magnetically_at_its_end() -> None:
    assert circuit_end("C6", "min") == pytest.approx(212, abs=1)
    assert circuit_end("C6", "min", theta=145) == pytest.approx(175, abs=1)
    assert circuit_end("C3", "max") == pytest.approx(1293, abs=1)


def test_copper_loop_is_phase_plus_neutral() -> None:
    assert copper_loop(2.5, 30, 70) == pytest.approx(2 * copper(2.5, 30, 70))


def test_shop_and_max_length_match_chapters_8_and_16() -> None:
    assert round(shop_board_ik3()) == 4919
    assert round(max_length(2.5, 160), 1) == 53.7
    assert round(max_length(1.5, 160), 1) == 32.2
    assert max_length(2.5, 160, m=2.5 / 1.5) < max_length(2.5, 160)


def test_shop_board_phase_neutral_matches_chapters_19_and_27() -> None:
    assert round(shop_board_ik1()) == 2440
