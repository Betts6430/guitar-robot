import pytest

from robot.chords import CHORDS
from robot.schedule import check_pick, schedule


def rounded(actions):
    """Round the times so tiny float differences don't fail a test."""
    return [(round(a[0], 6),) + a[1:] for a in actions]


def test_em_to_am_then_mute():
    # 60 BPM = 1 second per beat, so the times are easy to check.
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "shape", "Em", CHORDS["Em"]),   # presses (1,2) and (2,2)
        (0, "strum", "down", 0, 5),
        (2, "shape", "Am", CHORDS["Am"]),   # presses (2,2), (3,2) and (4,1)
        (2, "strum", "down", 1, 5),
        (4, "mute"),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0)) == [
        (0.9, "press", 1, 2),
        (0.9, "press", 2, 2),
        (1.0, "strum", "down", 0, 5),
        (2.9, "release", 1, 2),   # not in Am; releases go before presses
        (2.9, "press", 3, 2),     # (2,2) is in both chords, so it stays down
        (2.9, "press", 4, 1),
        (3.0, "strum", "down", 1, 5),
        (5.0, "release", 2, 2),
        (5.0, "release", 3, 2),
        (5.0, "release", 4, 1),
    ]


def test_tempo_sets_the_beat_length():
    song = {"title": "Test", "tempo": 120, "beats_per_bar": 4, "events": [(1, "strum", "up", 0, 5)]}
    assert rounded(schedule(song, press_time=0.1, lead_in=0)) == [(0.5, "strum", "up", 0, 5)]


def test_same_chord_twice_does_nothing_the_second_time():
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "shape", "E", CHORDS["E"]),
        (4, "shape", "E", CHORDS["E"]),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0)) == [
        (0.9, "press", 1, 2),
        (0.9, "press", 2, 2),
        (0.9, "press", 3, 1),
    ]


# ---- Pick hand timing: strum_lead, stroke_s and check_pick ----

def test_strums_start_early():
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [(1, "strum", "down", 0, 5)]}
    assert rounded(schedule(song, press_time=0.1, lead_in=0, strum_lead=0.05)) == [
        (0.95, "strum", "down", 0, 5),
    ]


def test_first_stroke_gets_ready_at_time_zero():
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [(1, "strum", "down", 0, 5)]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, stroke_s=0.2)) == [
        (0.0, "ready", "down", 0, 5),
        (2.0, "strum", "down", 0, 5),
    ]


def test_two_downs_need_a_ready_between():
    # The first down stroke ends past the high e; the second starts below the low E.
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "strum", "down", 0, 5),
        (1, "strum", "down", 0, 5),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, stroke_s=0.2)) == [
        (0.0, "ready", "down", 0, 5),
        (1.0, "strum", "down", 0, 5),
        (1.2, "ready", "down", 0, 5),
        (2.0, "strum", "down", 0, 5),
    ]


def test_down_then_up_needs_no_ready():
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "strum", "down", 0, 5),
        (1, "strum", "up", 0, 5),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, stroke_s=0.2)) == [
        (0.0, "ready", "down", 0, 5),
        (1.0, "strum", "down", 0, 5),
        (2.0, "strum", "up", 0, 5),
    ]


def test_up_then_down_share_the_higher_low_string():
    # G's up stroke would end below the low E, but Dsus4's down stroke starts
    # below the D string. Moving there would sound the low E and A, and a
    # lifted move takes too long, so G's last up stroke stops at the D string.
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "strum", "up", 0, 5),
        (1, "strum", "down", 2, 5),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, stroke_s=0.2)) == [
        (0.0, "ready", "up", 2, 5),
        (1.0, "strum", "up", 2, 5),
        (2.0, "strum", "down", 2, 5),
    ]


def test_down_after_up_starts_where_the_up_ended():
    # Dsus4's up stroke ends below the D string; Em7's down stroke starts
    # there too and skips the low E and A this once.
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "strum", "up", 2, 5),
        (1, "strum", "down", 0, 5),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, stroke_s=0.2)) == [
        (0.0, "ready", "up", 2, 5),
        (1.0, "strum", "up", 2, 5),
        (2.0, "strum", "down", 2, 5),
    ]


def test_ready_times_count_from_the_early_strum():
    song = {"title": "Test", "tempo": 60, "beats_per_bar": 4, "events": [
        (0, "strum", "down", 0, 5),
        (1, "strum", "down", 0, 5),
    ]}
    assert rounded(schedule(song, press_time=0.1, lead_in=1.0, strum_lead=0.05, stroke_s=0.2)) == [
        (0.0, "ready", "down", 0, 5),
        (0.95, "strum", "down", 0, 5),
        (1.15, "ready", "down", 0, 5),
        (1.95, "strum", "down", 0, 5),
    ]


def test_check_pick_accepts_enough_time():
    check_pick([
        (0.0, "ready", "down", 0, 5),
        (1.0, "strum", "down", 0, 5),
    ], ready_s=0.3)


def test_check_pick_rejects_a_short_gap():
    with pytest.raises(ValueError):
        check_pick([
            (1.2, "ready", "down", 0, 5),
            (1.4, "strum", "down", 0, 5),
        ], ready_s=0.3)
