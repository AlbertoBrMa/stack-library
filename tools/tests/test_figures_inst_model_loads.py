import math

from figures.inst_model_loads import (
    BANK_Q,
    I_NAMEPLATE,
    NOON_P,
    NOON_Q,
    ThermalRelay,
    led_cycle,
    rms,
    shifted,
    start_trajectory,
)


def test_led_group_matches_the_ngspice_netlist_of_chapter_21() -> None:
    cycle = led_cycle()
    phase = [i for _, i in cycle]
    neutral = [a + b + c for a, b, c in zip(
        phase, [i for _, i in shifted(cycle, 1 / 3)], [i for _, i in shifted(cycle, 2 / 3)],
        strict=True)]
    assert math.isclose(rms(phase), 9.45, rel_tol=0.02)
    assert math.isclose(max(phase), 33.8, rel_tol=0.03)
    assert math.isclose(rms(neutral) / rms(phase), math.sqrt(3), rel_tol=0.01)
    assert cycle[-1][0] < 20.0


def test_thermal_relay_never_trips_at_105_and_trips_in_7_s_at_72() -> None:
    relay = ThermalRelay()
    assert relay.trip_time(1.04 * I_NAMEPLATE) == math.inf
    assert math.isclose(relay.trip_time(7.2 * I_NAMEPLATE), 7.0)


def test_start_ends_near_the_nameplate_current_and_noon_bank_gives_0984() -> None:
    final_current, _ = start_trajectory()[-1]
    assert 6.5 < final_current < I_NAMEPLATE
    assert round(NOON_P / math.hypot(NOON_P, NOON_Q - BANK_Q), 3) == 0.984
