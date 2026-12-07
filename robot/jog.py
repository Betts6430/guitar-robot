"""jog.py: calibrate the pick hand on the guitar.

Run from the repo root:  python -m robot.jog

Type a command and press Enter. Every value you record is saved to
robot/pick_config.json straight away.

While jogging, the travel limits are opened wide and the motor runs at low
torque (config.JOG_TORQUE), so pushing against a tower does no harm. The
limits you record with lo / hi are the ones songs use.

If the motor stops answering, jog restarts itself. Everything you recorded
is already saved, and the controller keeps its position, so carry on
without homing again.
"""
import os
import sys
import time

from robot.pick import LostContact, PickHand, load_config, save_config

HELP = """
  h          home: push the carriage against the bass jaw tower first
  a / d      move 0.5 mm toward the low E / high e
  A / D      move 5 mm
  g 30       go to 30 mm
  x          free the motor so you can slide the carriage by hand
  w / s      tilt the servo +1 / -1 degree
  0 ... 5    this position is string N (0 = low E, 5 = high e)
  t / p / c  this servo angle is touch / play / clear
  lo / hi    the carriage is against the bass / treble tower: save that travel limit
  flip       + moves the wrong way: flip the direction, then home again
  down / up  one real stroke across all six strings
  ?          show what's saved
  q          quit (motor stops, pick lifts clear)
"""

LIMIT_MARGIN_MM = 3.0     # travel limits stop this far short of each tower


def save(cfg, limits):
    """Save cfg, with the recorded travel limits instead of the wide jogging ones."""
    saved = dict(cfg)
    saved["travel_min_mm"] = limits[0]
    saved["travel_max_mm"] = limits[1]
    save_config(saved)


def show(cfg, limits):
    print(f"  strings  {cfg['string_mm']}")
    print(f"  angles   clear {cfg['angle_clear']}, touch {cfg['angle_touch']}, play {cfg['angle_play']}")
    print(f"  limits   {limits[0]} to {limits[1]} mm, sign {cfg['sign']}")


def main():
    cfg = load_config()
    limits = [cfg["travel_min_mm"], cfg["travel_max_mm"]]   # the ones that get saved
    cfg["travel_min_mm"] = -150.0                          # wide open while jogging
    cfg["travel_max_mm"] = 250.0

    pick = PickHand(cfg)       # pick.cfg is this same dict, so changes apply at once
    pick.start()
    if "restarted" in sys.argv:
        print("Restarted. Carry on where you were (? shows what's saved).")
    else:
        print(HELP)
        print("Push the carriage against the bass jaw tower, then type h.")

    try:
        while True:
            cmd = input("jog> ").strip()

            try:
                if cmd == "q":
                    break

                elif cmd == "h":
                    pick.home()

                elif cmd in ("a", "d", "A", "D"):
                    step = {"a": -0.5, "d": 0.5, "A": -5.0, "D": 5.0}[cmd]
                    pick.goto(pick.position_mm() + step)

                elif cmd.startswith("g "):
                    pick.goto(float(cmd[2:]))

                elif cmd == "x":
                    pick.free()

                elif cmd in ("w", "s"):
                    step = 1 if cmd == "w" else -1
                    pick.set_angle(pick.servo.angle + step)

                elif cmd in ("0", "1", "2", "3", "4", "5"):
                    cfg["string_mm"][int(cmd)] = round(pick.position_mm(), 1)
                    save(cfg, limits)

                elif cmd in ("t", "p", "c"):
                    name = {"t": "touch", "p": "play", "c": "clear"}[cmd]
                    cfg["angle_" + name] = pick.servo.angle
                    save(cfg, limits)

                elif cmd == "lo":
                    limits[0] = round(pick.position_mm() + LIMIT_MARGIN_MM, 1)
                    save(cfg, limits)

                elif cmd == "hi":
                    limits[1] = round(pick.position_mm() - LIMIT_MARGIN_MM, 1)
                    save(cfg, limits)

                elif cmd == "flip":
                    cfg["sign"] = -cfg["sign"]
                    save(cfg, limits)
                    print("  flipped: push the carriage against the bass tower and home again (h)")

                elif cmd in ("down", "up"):
                    pick.ready(cmd, 0, 5)
                    time.sleep(1.0)        # the lifted move to the stroke's start
                    pick.strum(cmd, 0, 5)
                    time.sleep(1.0)        # the stroke itself (slow while calibrating)

                elif cmd == "?":
                    show(cfg, limits)

                else:
                    print(HELP)

                print(f"  at {pick.position_mm():.1f} mm, servo {pick.servo.angle:.0f} deg")

            except LostContact:
                # A fresh program talks to the motor fine, so become one.
                print("  lost contact with the motor: restarting jog (no need to home again)",
                      flush=True)
                os.execv(sys.executable, [sys.executable, "-m", "robot.jog", "restarted"])

            except (RuntimeError, ValueError) as error:
                print("  error:", error)

    finally:
        pick.stop()


if __name__ == "__main__":
    main()
