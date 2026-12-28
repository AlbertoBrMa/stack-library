from figures.inst_model_ev import cp_level, cp_wave, duty_for, house_january, night


def test_pilot_levels_and_duty_match_chapter_23() -> None:
    assert [round(cp_level(s), 1) for s in "ABC"] == [12.0, 8.8, 5.6]
    assert round(duty_for(32), 1) == 53.3


def test_pilot_wave_is_flat_in_a_and_swings_to_minus_12_in_b_and_c() -> None:
    wave = cp_wave(("A", "B", "C"), 50.0)
    assert wave[:2] == [(0.0, 12.0), (2.0, 12.0)]
    assert min(v for _, v in wave) == -12.0
    assert wave[-1][0] == 6.0


def test_january_night_with_and_without_management_matches_chapter_23() -> None:
    assert round(max(house_january(18 + m / 60) for m in range(840)) * 1000 / 230, 1) == 25.9
    free, managed = night(), night(limit=30)
    assert round(free.peak, 1) == 57.9
    assert round(managed.peak, 1) == 29.0
    assert round(managed.end * 60) % (24 * 60) == 2 * 60 + 31


def test_night_without_room_for_the_car_never_charges() -> None:
    blocked = night(limit=5.0)
    assert max(blocked.car) == 0.0
    assert blocked.peak == max(blocked.house)


def test_empty_battery_request_charges_nothing() -> None:
    assert max(night(energy=0.0).car) == 0.0
