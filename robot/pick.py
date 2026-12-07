"""pick.py: the pick hand (moteus capstan drive + MG996R lift).

Carriage positions are in mm from home (the carriage against the bass jaw
tower), increasing toward the high e. Motor positions are in rev.

play.py's timeline is plain time.sleep, so nothing here may make it wait
during a song. moteus is asyncio, so PickHand runs its own event loop in a
background thread. strum() and ready() hand a coroutine to that loop and
return at once; start(), home() and stop() wait for theirs. Every moteus
call happens on that one loop.

Numbers you choose (speeds, overshoot, settle time) are in config.py.
What jog.py measures on the guitar (direction sign, travel limits, string
positions, servo angles) is in pick_config.json, next to this file.

Test it on its own:  python -m robot.pick
"""
import asyncio
import json
import math
import threading
import time
import copy
from pathlib import Path

import moteus

from robot import config
from robot.hwservo import HwServo

CONFIG_PATH = Path(__file__).with_name("pick_config.json")

# Placeholders until jog.py measures the real values on the guitar.
DEFAULTS = {
    "sign": 1,                # +1 if +rev moves the carriage toward the high e, else -1
    "travel_min_mm": 2.0,     # software limits, a few mm inside each jaw tower
    "travel_max_mm": 68.0,
    "string_mm": [10.0, 20.1, 30.1, 40.2, 50.2, 60.3],   # low E .. high e
    "angle_clear": 6.0,       # servo degrees; the sign depends on mounting
    "angle_touch": 0.0,
    "angle_play": -3.0,
}


def load_config(path=CONFIG_PATH):
    """A copy of DEFAULTS, updated with the JSON file's values if it exists."""
    cfg = copy.deepcopy(DEFAULTS)

    if path.exists():
        with open(path) as f:
            cfg.update(json.load(f))

    return cfg


def save_config(cfg, path=CONFIG_PATH):
    """Write cfg as JSON, indent=2 (jog.py calls this)."""
    if path.exists():
        with open(path) as f:
            json.dump(cfg, f, indent=2)
            f.write("\n")


def travel_time(d_mm, v, a):
    """Seconds for a move of dist_mm that starts and ends at rest."""
    if d_mm == 0:
        return 0

    d = abs(d_mm) / config.MM_PER_REV

    if d > v * v / a:              # reaches top speed
        return d / v + v / a
    
    return 2 * math.sqrt(d / a)    # never reaches top speed


def _print_error(future):
    """Nobody waits for a strum's result, so print its error instead of losing it."""
    if not future.cancelled() and future.exception() is not None:
        print(f"pick: {future.exception()!r}")


class PickHand:
    def __init__(self, cfg=None):
        self.cfg = cfg or load_config()
        self.motor = moteus.Controller(id=config.PICK_MOTOR_ID)
        self.servo = None                # HwServo, made in start()
        self.level = None                # "clear" / "touch" / "play"
        self.busy = asyncio.Lock()       # one stroke or ready at a time
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    # ---------- the background loop (done) ----------
    def _wait(self, coro):
        """Run coro on the pick's loop and wait for its result."""
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()

    def _start(self, coro):
        """Run coro on the pick's loop and return at once."""
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        future.add_done_callback(_print_error)

    # ---------- units ----------
    def mm_to_rev(self, mm):
        """Uses config.MM_PER_REV and cfg["sign"]."""
        sign = self.cfg["sign"]

        return sign * mm / config.MM_PER_REV


    def rev_to_mm(self, rev):
        """Inverse of mm_to_rev."""
        sign = self.cfg["sign"]
        
        return sign * rev * config.MM_PER_REV

    # ---------- setup (these wait) ----------
    def start(self):
        """Stop the motor (clears faults and timeouts), make the HwServo,
        lift to clear. For example: self._wait(self.motor.set_stop())."""

    def home(self):
        """The carriage is against the bass jaw tower: call this spot 0 mm.
        Motor stopped first, then set_output_exact(position=0.0)."""

    def position_mm(self):
        """Where the carriage is now, in mm (query the motor)."""

    # ---------- during a song (these return at once) ----------
    def strum(self, direction, low, high):
        """One stroke across strings low..high: self._start(self._strum(...))."""

    def ready(self, direction, low, high):
        """Get to the start of that stroke without sounding anything:
        self._start(self._ready(...))."""

    async def _strum(self, direction, low, high):
        """On the loop. Inside `async with self.busy:` (which waits for a
        ready that's still running; print how late if it did): lift to play
        if it isn't already, then one _goto(end, wait=False)."""

    async def _ready(self, direction, low, high):
        """On the loop, inside `async with self.busy:`. Lift to clear, sleep
        config.LIFT_SETTLE_S, _goto(start, wait=True), lift to play, sleep
        config.LIFT_SETTLE_S."""

    async def _goto(self, mm, v=None, a=None, torque=None, wait=True):
        """Move the carriage to mm.

        - Clamp mm to the travel limits first.
        - v and a default to config.STRUM_V / STRUM_A, torque to MAX_TORQUE.
        - set_position(..., velocity=0.0, watchdog_timeout=math.nan, query=True).
        - wait=False: send once and return.
        - wait=True: resend every 10 ms until within config.ARRIVE_MM; raise
          on a fault or after config.MOVE_TIMEOUT_S. Return the position in mm.
        """

    def stroke_span(self, direction, low, high):
        """(start_mm, end_mm). Down: config.OVERSHOOT_MM below string low to
        OVERSHOOT_MM above string high (positions from cfg["string_mm"]).
        Up: the reverse."""

    # ---------- lift ----------
    def lift(self, level):
        """Servo to cfg["angle_" + level]; remember it in self.level."""

    def set_angle(self, deg):
        """Raw servo angle, for jog.py while calibrating."""

    # ---------- shutdown (waits) ----------
    def stop(self):
        """Motor set_stop(), lift to clear. Don't release the servo:
        a limp servo drops the pick onto the strings."""

    def release_servo(self):
        """Stop the servo pulses. Only at the very end, pick already clear."""


def _demo():
    """Bench test (bare motor) or on the guitar: four slow-ish strokes."""
    pick = PickHand()
    pick.start()
    input("Carriage against the bass jaw tower (bench: anywhere), then Enter ")
    pick.home()
    try:
        pick.ready("down", 0, 5)
        time.sleep(1.0)
        for direction in ["down", "up", "down", "up"]:
            pick.strum(direction, 0, 5)
            time.sleep(1.0)
    finally:
        pick.stop()


if __name__ == "__main__":
    _demo()
