"""pick.py: the pick hand (moteus capstan drive + MG996R lift).

Carriage positions are in mm from home (the carriage against the bass jaw
tower), increasing toward the high e. Motor positions are in rev.

play.py's timeline is plain time.sleep, so nothing here may make it wait
during a song. moteus is asyncio, so PickHand runs its own event loop in a
background thread. strum() and ready() hand a coroutine to that loop and
return at once; start(), home(), goto() and stop() wait for theirs. Every
moteus call happens on that one loop.

Numbers you choose (speeds, overshoot, settle time) are in config.py.
What jog.py measures on the guitar (direction sign, travel limits, string
positions, servo angles) is in pick_config.json, next to this file.

Test it on its own:  python -m robot.pick
"""
import asyncio
import copy
import json
import math
import threading
import time
from pathlib import Path

import moteus

from robot import config
from robot.hwservo import HwServo

CONFIG_PATH = Path(__file__).with_name("pick_config.json")

REPLY_TIMEOUT_S = 0.5   # longest wait for the motor to answer one command
SETTLE_S = 0.05         # extra time after a move's predicted end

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
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")


def travel_time(d_mm, v, a):
    """Seconds for a move of d_mm that starts and ends at rest."""
    if d_mm == 0:
        return 0

    d = abs(d_mm) / config.MM_PER_REV
    if d > v * v / a:              # reaches top speed
        return d / v + v / a
    return 2 * math.sqrt(d / a)    # never reaches top speed


class LostContact(RuntimeError):
    """The motor stopped answering. The moteus library can't recover from a
    lost answer inside one program, but a fresh program talks to it fine."""
    def __init__(self):
        super().__init__("lost contact with the motor: restart the program (no need "
                         "to home again unless the 24 V was unplugged)")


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
        self.stopped = True              # stop() sets this so moves in progress give up
        self.target_mm = 0.0             # where the last move was sent
        self.done_at = 0.0               # when the last move should have finished
        self.busy = asyncio.Lock()       # one stroke or ready at a time
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    # ---------- the background loop ----------
    def _wait(self, coro, timeout=5.0):
        """Run coro on the pick's loop and wait for its result.
        Raises LostContact instead of hanging if it takes longer than timeout."""
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        try:
            return future.result(timeout=timeout)
        except TimeoutError:
            raise LostContact()

    def _start(self, coro):
        """Run coro on the pick's loop and return at once."""
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        future.add_done_callback(_print_error)

    async def _send(self, command):
        """Send one motor command. Gives up after REPLY_TIMEOUT_S, because a
        reply that never comes would otherwise jam every later command."""
        try:
            return await asyncio.wait_for(command, timeout=REPLY_TIMEOUT_S)
        except asyncio.TimeoutError:
            raise LostContact()

    # ---------- units ----------
    def mm_to_rev(self, mm):
        """Carriage mm -> motor rev."""
        return self.cfg["sign"] * mm / config.MM_PER_REV

    def rev_to_mm(self, rev):
        """Motor rev -> carriage mm."""
        return self.cfg["sign"] * rev * config.MM_PER_REV

    # ---------- setup (these wait) ----------
    def start(self):
        """Stop the motor (clears faults and timeouts), start the servo,
        lift the pick clear."""
        self._wait(self._send(self.motor.set_stop()))
        self.servo = HwServo(angle=self.cfg["angle_clear"])   # starts clear, never dips
        self.lift("clear")
        self.target_mm = self.position_mm()
        self.stopped = False

    def home(self):
        """The carriage is against the bass jaw tower: call this spot 0 mm."""
        self._wait(self._send(self.motor.set_stop()))
        self._wait(self._send(self.motor.set_output_exact(position=0.0)))
        self.target_mm = 0.0

    def free(self):
        """Stop the motor so the carriage slides by hand. Any move takes hold again."""
        self._wait(self._send(self.motor.set_stop()))

    def position_mm(self):
        """Where the carriage is now, in mm. The only call that needs the
        motor to answer back, so songs never use it."""
        result = self._wait(self._send(self.motor.query()))
        return self.rev_to_mm(result.values[moteus.Register.POSITION])

    def goto(self, mm, v=config.JOG_V, a=config.JOG_A, torque=config.JOG_TORQUE):
        """Move slowly to mm and wait until it's there (jog.py uses this)."""
        return self._wait(self._goto(mm, v, a, torque))

    # ---------- during a song (these return at once) ----------
    def strum(self, direction, low, high):
        """One stroke across strings low..high."""
        self._start(self._strum(direction, low, high))

    def ready(self, direction, low, high):
        """Get to the start of that stroke without sounding anything."""
        self._start(self._ready(direction, low, high))

    async def _strum(self, direction, low, high):
        """Pick down to play, then one move to the stroke's end."""
        asked = time.perf_counter()
        async with self.busy:                    # waits here if a ready is still running
            if self.stopped:
                return
            late = time.perf_counter() - asked
            if late > 0.01:
                print(f"pick: strum {late * 1000:.0f} ms late")

            if self.level != "play":
                self.lift("play")
                await asyncio.sleep(config.LIFT_SETTLE_S)

            start, end = self.stroke_span(direction, low, high)
            await self._goto(end, wait=False)    # _goto sets done_at

    async def _ready(self, direction, low, high):
        """Lift, move to the stroke's start, lower back to play."""
        async with self.busy:
            # Never lift in the middle of a stroke.
            still_moving = self.done_at - time.perf_counter()
            if still_moving > 0:
                await asyncio.sleep(still_moving)

            start, end = self.stroke_span(direction, low, high)
            self.lift("clear")
            await asyncio.sleep(config.LIFT_SETTLE_S)
            await self._goto(start)
            if self.stopped:
                return
            self.lift("play")
            await asyncio.sleep(config.LIFT_SETTLE_S)

    async def _goto(self, mm, v=config.STRUM_V, a=config.STRUM_A,
                    torque=config.MAX_TORQUE, wait=True):
        """Move the carriage to mm, kept inside the travel limits.
        The move is sent once, without asking the motor to answer (lost
        answers are what jammed the program). The motor finishes the move
        by itself. done_at is when it should be there; wait=True sleeps
        until then. Returns mm."""
        if self.stopped:
            return self.target_mm
        mm = max(self.cfg["travel_min_mm"], min(mm, self.cfg["travel_max_mm"]))
        distance = abs(mm - self.target_mm)

        await self._send(self.motor.set_position(
            position=self.mm_to_rev(mm),
            velocity=0.0,                # come to rest at the target
            velocity_limit=v,
            accel_limit=a,
            maximum_torque=torque,
            watchdog_timeout=math.nan,   # no 100 ms watchdog
            query=False))                # no answer needed
        self.target_mm = mm

        move_s = travel_time(distance, v, a) + SETTLE_S
        self.done_at = time.perf_counter() + move_s
        if wait:
            await asyncio.sleep(move_s)
        return mm

    def stroke_span(self, direction, low, high):
        """(start_mm, end_mm) of a stroke. Down goes from just below string
        low to just above string high; up is the reverse."""
        strings = self.cfg["string_mm"]
        below_low = strings[low] - config.OVERSHOOT_MM
        above_high = strings[high] + config.OVERSHOOT_MM

        if direction == "down":
            return below_low, above_high
        return above_high, below_low

    # ---------- lift ----------
    def lift(self, level):
        """Servo to the clear, touch or play angle from the config."""
        self.servo.set_angle(self.cfg["angle_" + level])
        self.level = level

    def set_angle(self, deg):
        """Raw servo angle, for jog.py while calibrating."""
        self.servo.set_angle(deg)
        self.level = None

    # ---------- shutdown (waits) ----------
    def stop(self):
        """Stop the motor and lift the pick clear. The servo stays powered:
        a limp servo drops the pick onto the strings."""
        self.stopped = True
        try:
            self._wait(self._send(self.motor.set_stop()))
        except RuntimeError:                     # LostContact is one
            print("pick: couldn't send the stop. If the motor is still humming, unplug the 24 V.")
        if self.servo is not None:
            self.lift("clear")

    def release_servo(self):
        """Stop the servo pulses. Only at the very end, pick already clear."""
        self.servo.release()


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
