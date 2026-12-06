"""Runs the whole pipeline.

    python -m robot.play                  play songs/demo.txt on the robot
    python -m robot.play songs/other.txt  play a different song
    python -m robot.play --dry-run        print instead of moving (works on a laptop)
    python -m robot.play --list           print the events and actions, then stop
    python -m robot.play --no-pick        chord hand only, strums are printed
    python -m robot.play --home           home the pick hand first (carriage against the bass tower)
    python -m robot.play --button         wait for the start button before playing

Demo:  python -m robot.play --home --button songs/wonderwall.txt
"""
import sys
import time

from robot import config
from robot.arrange import check_song
from robot.hardware import DryRunHardware, PiHardware
from robot.parse import parse_file
from robot.schedule import check_pick, schedule


def do_action(hw, action):
    event_type = action[1]

    if event_type == "press":
        _, _, string, fret = action
        hw.press(string, fret)

    elif event_type == "release":
        _, _, string, fret = action
        hw.release(string, fret)

    elif event_type == "strum":
        _, _, direction, low, high = action
        hw.strum(direction, low, high)

    elif event_type == "ready":
        _, _, direction, low, high = action
        hw.ready(direction, low, high)

    else:
        raise ValueError(f"Unknown action {event_type}")


def run_timeline(actions, hw):
    """Do each action at its time, counting from when this function starts.
    Ctrl+C stops it, and every solenoid is switched off however it ends.
    """
    start_time = time.perf_counter()
    try:
        for action in actions:
            # Action time is the start_time + desired_time
            target_time = start_time + action[0]

            # Sleep until we reach the target_time (or 0s if actions are on the same beat)
            time.sleep(max(0, target_time - time.perf_counter()))

            late = time.perf_counter() - target_time
            if late > 0.01:
                print(f"warning: {late * 1000:.0f} ms late")

            do_action(hw, action)

    except KeyboardInterrupt:
        print("Stopped.")

    finally:
        hw.all_off()


def make_pick(home):
    """Start the pick hand, and home it if asked."""
    from robot.pick import PickHand   # needs moteus, so only imported on the Pi
    pick = PickHand()
    pick.start()
    if home:
        input("Push the carriage against the bass jaw tower, then press Enter ")
        pick.home()
    return pick


def wait_for_button():
    from gpiozero import Button       # only installed on the Pi
    button = Button(config.START_BUTTON_PIN)   # to ground, internal pull-up
    print("Press the start button.")
    button.wait_for_press()


def main():
    args = sys.argv[1:]
    files = [a for a in args if not a.startswith("--")]
    song = parse_file(files[0] if files else config.DEFAULT_SONG)
    dry = "--dry-run" in args or "--list" in args

    # A dry run pretends the whole grid is built; a real run only allows what's wired.
    if dry:
        available = {(s, f) for s in range(6) for f in config.GRID_FRETS}
    else:
        available = set(config.PIN_MAP)

    check_song(song, available, config.CLAMPED)
    actions = schedule(song, strum_lead=config.STRUM_LEAD_S, stroke_s=config.STROKE_S)
    if "--no-pick" not in args:
        check_pick(actions, config.READY_S)   # refuses patterns too fast for the pick hand

    if "--list" in args:
        for line in song["events"] + actions:
            print(line)
        return

    if dry:
        hw = DryRunHardware()
    else:
        pick = None if "--no-pick" in args else make_pick("--home" in args)
        hw = PiHardware(config.PIN_MAP, pick)
        if "--button" in args:
            wait_for_button()

    print(f"Playing {song['title']}. Ctrl+C to stop.")
    run_timeline(actions, hw)


if __name__ == "__main__":
    main()
