"""Stage 3: events in beats -> actions in seconds.

Each action is a tuple that starts with its time in seconds:
    (0.92, "press", 1, 2)          solenoid on at string 1, fret 2
    (2.92, "release", 1, 2)        solenoid off
    (1.00, "strum", "down", 0, 5)  pick across strings 0 to 5
    (0.00, "ready", "down", 0, 5)  pick lifted to the start of that stroke

Pick hand rules (new; tests/test_schedule.py checks them):
- Strums start strum_lead seconds before their beat, so the pick crosses
  the middle strings on the beat. Presses stay press_time before the beat.
- A down stroke starts below string low and ends above string high; an up
  stroke is the reverse. A stroke must never cross a string outside its
  chord, and a lifted move takes longer than one eighth note, so:
  * where an up stroke is followed by a down stroke, both use the higher
    of their two low strings (one stroke drops a string or two instead of
    sounding a wrong one). high is 5 for every chord, so it never needs this.
  * when a stroke still doesn't start where the previous one ended (two
    strokes the same way), the pick has to get there lifted. With stroke_s
    given, schedule() adds a ("ready", direction, low, high) action
    stroke_s seconds after the previous strum action. The first stroke's
    ready goes at 0.0. With stroke_s=None: no ready actions and no
    low-string changes (the old behaviour).
- check_pick(actions, ready_s) raises ValueError when a ready action has
  less than ready_s seconds before the next strum: the pattern is too fast
  for the pick hand.
"""
from robot import config
from robot.arrange import positions_needed

# When actions share a time: release first, then press, then ready, then strum.
KIND_ORDER = {"release": 0, "press": 1, "ready": 2, "strum": 3}


def action_order(action):
    '''Sort key: by time, then by KIND_ORDER, then by string and fret'''
    return (action[0], KIND_ORDER[action[1]], action[2:])


def beat_to_seconds(beat, tempo, lead_in):
    '''Converts each beat to a time in seconds'''
    return lead_in + 60 * beat / tempo


def change_chord(current, frets, when):
    '''Returns (actions, new_positions) for switching from current to the new chord'''
    new = positions_needed(frets)
    actions = []

    # Positions that aren't needed anymore are released
    for string, fret in current - new:
        actions.append((when, "release", string, fret))

    # Positions that aren't pressed yet but are needed are pressed
    for string, fret in new - current:
        actions.append((when, "press", string, fret))

    return actions, new


def schedule(song, press_time=config.PRESS_S, lead_in=config.LEAD_IN_S,
             strum_lead=0.0, stroke_s=None):
    '''Turns a songs events into a sorted list of actions.
    strum_lead and stroke_s: see the pick hand rules at the top.'''
    # TODO (pick hand): use strum_lead and stroke_s as the rules above say.
    # Until then they're ignored, so strums land on the beat with no ready actions.
    current = set()
    actions = []

    for event in song["events"]:
        t = beat_to_seconds(event[0], song["tempo"], lead_in)
        event_type = event[1]

        if event_type == "shape":
            _, _, _, frets = event
            changes, current = change_chord(current, frets, t - press_time)
            actions += changes

        elif event_type == "strum":
            _, _, direction, low, high = event
            actions.append((t, "strum", direction, low, high))

        elif event_type == "mute":
            changes, current = change_chord(current, (None, None, None, None, None, None), t)
            actions += changes

    return sorted(actions, key=action_order)


def check_pick(actions, ready_s=config.READY_S):
    '''Raise ValueError if a ready action has less than ready_s seconds
    before the next strum. Say when, and how much time it had.'''
    # TODO (pick hand)
