#!/usr/bin/env python3
"""pick.py: the pick hand (moteus capstan drive + MG996R lift).

Carriage positions are in mm from home (carriage against the bass jaw
tower), increasing toward the high e. Motor positions are in rev.
Calibrated values live in pick_config.json (jog.py writes it).
"""
import asyncio
import json
import math
import time
from pathlib import Path

import moteus

from hwservo import HwServo   # move the class out of bench/servo_test.py;
                              # match the import style of your chord-hand modules

MM_PER_REV = 94.25            # 15 mm drum radius: 2 * pi * 15
ARRIVE_MM = 1.0               # close enough to count as arrived
MOVE_TIMEOUT_S = 3.0
CONFIG_PATH = Path(__file__).with_name("pick_config.json")

# Placeholders until Sunday's calibration overwrites them.
DEFAULTS = {
    "sign": 1,                # +1 if +rev moves the carriage toward the high e, else -1
    "travel_min_mm": 2.0,     # software limits, a few mm inside each jaw tower
    "travel_max_mm": 68.0,
    "string_mm": [10.0, 20.1, 30.1, 40.2, 50.2, 60.3],   # low E .. high e
    "overshoot_mm": 4.0,      # how far past the outer string a stroke goes
    "angle_clear": 6.0,       # servo degrees; the sign depends on mounting
    "angle_touch": 0.0,
    "angle_play": -3.0,
    "lift_settle_s": 0.08,    # wait after a lift change before moving
    "strum_v": 9.0,           # rev/s
    "strum_a": 150.0,         # rev/s^2
    "jog_v": 1.0,
    "jog_a": 10.0,
    "jog_torque": 0.2,        # N*m
    "max_torque": 0.5,        # N*m
}


def load_config(path=CONFIG_PATH):
    """A copy of DEFAULTS, updated with the JSON file's values if it exists."""


def save_config(cfg, path=CONFIG_PATH):
    """Write cfg as JSON, indent=2 (jog.py calls this)."""


def travel_time(dist_mm, v_rev_s, a_rev_s2):
    """Seconds for a move of dist_mm that starts and ends at rest.

    Same formula as bringup.py after converting mm to rev.
    Real moves settle ~45 ms later than this at strum speeds.
    """


class PickHand:
    def __init__(self, cfg=None):
        self.cfg = cfg or load_config()
        self.motor = moteus.Controller(id=1)
        self.servo = None         # HwServo, created in start()
        self.level = None         # "clear" / "touch" / "play"

    # ---------- units ----------
    def mm_to_rev(self, mm):
        """Uses MM_PER_REV and cfg['sign']."""

    def rev_to_mm(self, rev):
        """Inverse of mm_to_rev."""

    # ---------- setup ----------
    async def start(self):
        """Stop the motor (clears faults/timeouts), create the HwServo,
        lift to clear."""

    async def home(self):
        """The carriage has been pushed against the bass jaw tower by hand:
        call this spot 0 mm. Motor stopped first, then
        set_output_exact(position=0.0)."""

    # ---------- motor ----------
    async def position_mm(self):
        """Query the motor; return the carriage position in mm."""

    async def goto(self, mm, v=None, a=None, torque=None, wait=True):
        """Move the carriage to mm.

        - Clamp mm to the travel limits first.
        - v and a default to the strum limits, torque to max_torque.
        - set_position(..., velocity=0.0, watchdog_timeout=math.nan).
        - wait=False: send once and return (the player runs its own clock).
        - wait=True: resend every 10 ms until within ARRIVE_MM; raise on a
          fault or after MOVE_TIMEOUT_S. Return the final position in mm.
        """

    # ---------- lift ----------
    def lift(self, level):
        """Servo to cfg['angle_' + level]; remember it in self.level."""

    def set_angle(self, deg):
        """Raw servo angle, for jog.py while calibrating."""

    # ---------- strokes ----------
    def stroke_span(self, direction, first_string=0):
        """(start_mm, end_mm) of one stroke.

        "down" = low E toward high e: starts overshoot_mm outside string
        first_string (0 = low E), ends overshoot_mm past the high e.
        "up" is the reverse.
        """

    def stroke_time(self, direction, first_string=0):
        """travel_time() of that span at the strum limits."""

    def stroke_lead(self, direction, first_string=0):
        """Seconds from stroke start until the pick crosses the middle of
        its strings. The move is symmetric and the overshoot is equal at
        both ends, so this is exactly half of stroke_time()."""

    async def stroke(self, direction, first_string=0, ghost=False, wait=False):
        """One stroke.

        - If the carriage isn't at this stroke's start (e.g. the first
          stroke), goto(start, wait=True) first, pick at clear.
        - Normal: make sure the lift is at play (sleep lift_settle_s if
          it just changed), then goto(end, wait=wait).
        - Ghost: lift to clear, sleep lift_settle_s, goto(end, wait=True),
          then back to play. Ghosts take settle + move + settle, so the
          player has to start them earlier than normal strokes.
        """

    # ---------- shutdown ----------
    async def stop(self):
        """Motor set_stop(); lift to clear. Don't release the servo here:
        a limp servo drops the pick onto the strings."""

    def release_servo(self):
        """Stop the servo pulses. Only at the very end, pick already clear."""


async def _demo():
    """Bench test tonight (bare motor) or Sunday (on the guitar)."""
    # pick = PickHand()
    # await pick.start()
    # input("Carriage against the bass tower (bench: anywhere), then Enter ")
    # await pick.home()
    # try:
    #     start, _ = pick.stroke_span("down")
    #     await pick.goto(start, v=1, a=5)
    #     pick.lift("play")
    #     for d in ["down", "up", "down", "up"]:
    #         await pick.stroke(d, wait=True)
    # finally:
    #     await pick.stop()


if __name__ == "__main__":
    asyncio.run(_demo())