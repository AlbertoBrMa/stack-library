import pytest
from figures.inst_model_supply import (
    AL,
    FEEDER_LENGTH,
    NETWORK,
    SERVICE_LENGTH,
    SIMULTANEITY,
    SOURCE_LOOP,
    ik1,
    loop,
    simultaneity,
)


def test_aluminium_resistance_grows_with_the_nrz002_coefficient() -> None:
    assert AL[240].r(20) == AL[240].r20
    assert AL[240].r(90) == pytest.approx(0.1603, abs=1e-4)
    assert AL[50].r(90) == pytest.approx(0.822, abs=1e-3)


def test_reference_feeder_gives_the_short_circuit_currents_of_chapter_3() -> None:
    assert ik1(FEEDER_LENGTH, SERVICE_LENGTH, "max") == pytest.approx(3402, abs=1)
    assert ik1(FEEDER_LENGTH, SERVICE_LENGTH, "min") == pytest.approx(2452, abs=1)
    assert ik1(0, 0, "max") == pytest.approx(20122, abs=1)
    assert abs(loop(0, 0, 20)) == 0


def test_short_circuit_current_falls_with_distance() -> None:
    distances = (0, 50, 100, 150, 300)
    values = [ik1(d, SERVICE_LENGTH, "max") for d in distances]
    assert values == sorted(values, reverse=True)
    assert all(ik1(d, SERVICE_LENGTH, "min") < v for d, v in zip(distances, values, strict=True))


def test_network_loop_adds_its_stretches_and_the_source_is_symmetrical() -> None:
    assert loop(FEEDER_LENGTH, SERVICE_LENGTH, 20) == pytest.approx(
        sum((s.loop(s.metres, 20) for s in NETWORK), 0j))
    assert SOURCE_LOOP["max"] == pytest.approx(complex(0.003493, 0.012132), abs=1e-6)


def test_simultaneity_follows_table_1_and_its_line_above_21() -> None:
    assert len(SIMULTANEITY) == 21
    assert simultaneity(1) == 1
    assert simultaneity(14) == 11.3
    assert simultaneity(21) == 15.3
    assert simultaneity(30) == pytest.approx(19.8)
    assert simultaneity(100) == pytest.approx(54.8)
