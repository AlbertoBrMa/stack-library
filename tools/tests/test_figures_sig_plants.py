import math

import pytest
from figures.sig_plants import (
    ADC_MAX,
    P_HEATER,
    P_LIMIT,
    Pid,
    Thermal,
    ntc_celsius,
    ntc_code,
    thermal_loop,
    thermal_run,
)


def test_limits_match_the_book() -> None:
    assert P_HEATER == 14.4
    assert P_LIMIT == 10.08


def test_thermal_plant_settles_at_five_kelvin_per_watt() -> None:
    q = Thermal()
    q.advance(4.0, 4000)
    assert abs(q.td - 45.0) < 0.05
    assert abs(q.ts - q.td) < 0.05


def test_ntc_reading_round_trips_within_a_code() -> None:
    q = Thermal(td=60.0, ts=60.0)
    assert 821 <= q.adc() <= 823
    assert abs(q.measured() - 60.0) < 0.2


def test_ntc_extreme_codes_do_not_divide_by_zero() -> None:
    assert ntc_code(-200.0) == 0
    assert ntc_celsius(0) == ntc_celsius(1)
    assert ntc_code(500.0) == ADC_MAX
    assert math.isfinite(ntc_celsius(ADC_MAX))


def test_thermal_run_reaches_open_loop_steady_state() -> None:
    samples = thermal_run(lambda _t, _m: 5.0, t_end=4000.0, dt=0.5)
    t, t_dis, t_sen, p = samples[-1]
    assert t == 4000.0
    assert abs(t_dis - 50.0) < 0.05
    assert abs(t_sen - 50.0) < 0.05
    assert p == 5.0


def test_thermal_run_limits_power_and_applies_change() -> None:
    samples = thermal_run(lambda _t, _m: 100.0, t_end=4000.0, change=(10.0, 2.5), p_max=2.0)
    assert max(s[3] for s in samples) == 2.0
    assert abs(samples[-1][1] - 30.0) < 0.05


def test_thermal_run_does_not_modify_the_given_plant() -> None:
    plant = Thermal()
    thermal_run(lambda _t, _m: 5.0, plant, t_end=100.0, change=(10.0, 2.5))
    assert (plant.td, plant.rth) == (25.0, 5.0)


def test_pid_matches_chapter_20_cold_start_with_and_without_antiwindup() -> None:
    peaks = []
    for aw in ("ninguno", "pinza"):
        control = Pid(2.0, 120.0, antiwindup=aw).controller(lambda _t: 50.0)
        run = thermal_run(control, t_end=2500.0)
        peaks.append(round(max(s[2] for s in run), 2))
    assert peaks == [60.8, 50.0]


def test_pid_integral_removes_offset_from_operating_point() -> None:
    control = Pid(2.0, 120.0, i0=4.6).controller(lambda t: 48.0 if t < 100 else 50.0)
    run = thermal_run(control, t_end=1500.0, t0=48.0)
    assert abs(run[-1][2] - 50.0) < 0.01


def test_pid_controller_starts_fresh_each_run() -> None:
    pid = Pid(2.0, 120.0)
    first = thermal_run(pid.controller(lambda _t: 50.0), t_end=200.0)
    again = thermal_run(pid.controller(lambda _t: 50.0), t_end=200.0)
    assert first == again
    assert pid.i == 0.0


def test_pid_clamp_keeps_the_startup_overshoot_small() -> None:
    sensor, _, power = thermal_loop(Pid(2, 120, ts=1), lambda _t: 60, 1500)
    assert max(y for _, y in sensor) < 60.5
    assert max(u for _, u in power) <= P_LIMIT


def test_pid_without_antiwindup_overshoots() -> None:
    sensor, _, _ = thermal_loop(Pid(2, 120, ts=1, antiwindup="ninguno"), lambda _t: 60, 1500)
    assert max(y for _, y in sensor) > 70


def test_pid_back_calculation_bleeds_the_integral_while_saturated() -> None:
    pid = Pid(1.0, 10.0, ts=1.0, u_max=1.0, antiwindup="retrocalculo", tt=10.0)
    pid.step(10.0, 0.0)
    assert pid.i == pytest.approx(1.0 + 0.1 * (1.0 - 10.0))


def test_pid_symmetric_saturation_with_feedforward_and_setpoint_weight() -> None:
    pid = Pid(2.0, ts=0.1, u_min=-1.0, u_max=1.0, b=0.5)
    assert pid.step(1.0, 0.0, ff=0.25) == pytest.approx(1.0)
    assert Pid(2.0, u_min=-1.0, u_max=1.0).step(-5.0, 0.0) == -1.0
    assert Pid(1.0, u_min=-9.0, u_max=9.0, b=0.5).step(2.0, 0.0, ff=0.25) == pytest.approx(1.25)
