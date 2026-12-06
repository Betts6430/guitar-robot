"""Stage 2: check the song fits the robot.

The chord hand has one solenoid per (string, fret) in config.PIN_MAP.
Open (0) and muted (None) strings don't need one.
"""


def positions_needed(frets):
    """The positions a chord has to press, as a set of (string, fret).
    C = (None, 3, 2, 0, 1, 0)  ->  {(1, 3), (2, 2), (4, 1)}
    """
    positions = {(string, fret) for string, fret in enumerate(frets) if fret}

    return positions


def check_song(song, available, clamped=frozenset()):
    """Raise ValueError if any chord needs a position that isn't in
    `available` (a set of (string, fret)). Name the chord in the message.

    `clamped` is the set of positions the felt holds down all the time.
    They count as covered, and every chord must use them, because the felt
    never lets go: a chord that wants B or high e open or at another fret
    can't be played."""
    missing_by_chord = {}
    wrong_by_chord = {}
    for event in song["events"]:
        if event[1] == "shape":
            beat, kind, name, frets = event
            missing = positions_needed(frets) - available - clamped
            if missing:
                missing_by_chord[name] = sorted(missing)
            wrong = sorted((string, fret) for string, fret in clamped if frets[string] != fret)
            if wrong:
                wrong_by_chord[name] = wrong

    if missing_by_chord:
        lines = [f"  {name} needs {missing}" for name, missing in missing_by_chord.items()]
        raise ValueError("these chords need solenoids that aren't wired yet:\n" + "\n".join(lines))
    if wrong_by_chord:
        lines = [f"  {name} doesn't use {wrong}" for name, wrong in wrong_by_chord.items()]
        raise ValueError("the felt holds these positions down, but these chords leave them out:\n"
                         + "\n".join(lines))

