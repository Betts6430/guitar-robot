#!/usr/bin/env python3
"""bringup.py: first moves of the mj5208 on its desk stand.

Moves the bare rotor out and back by one strum length (0.53 rev = 50 mm)
at faster and faster limits. Prints how long each move took next to the
time travel_time() will predict, plus the peak torque used.

Run from the chord-hand venv:  python bringup.py
Ctrl-C at any time stops the motor.
"""
import asyncio
import math
import time

import moteus

MOVE_REV = 0.53       # 50 mm of carriage travel / 94.25 mm per rev
MAX_TORQUE = 0.5      # N*m, same cap as on the guitar
POS_TOL = 0.01         # rev: close enough to count as arrived...
VEL_TOL = 0.05        # rev/s: ...and slow enough
MOVE_TIMEOUT = 5.0    # s: give up on a move after this

# (velocity_limit in rev/s, accel_limit in rev/s^2), slowest first
STEPS = [(1, 2), (3, 20), (5, 50), (9, 150), (12, 300)]


def predicted_time(dist, v, a):
    """Time for a move that starts and ends at rest."""
    if dist > v * v / a:              # reaches top speed
        return dist / v + v / a
    return 2 * math.sqrt(dist / a)    # never reaches top speed


async def move(c, target, v, a):
    """Resend the move every 10 ms until it arrives.

    Returns (seconds taken, peak |torque| in N*m).
    """
    t0 = time.monotonic()
    peak = 0.0
    while True:
        r = await c.set_position(
            position=target,
            velocity=0.0,                # come to rest at the target
            velocity_limit=v,
            accel_limit=a,
            maximum_torque=MAX_TORQUE,
            watchdog_timeout=math.nan,   # no 100 ms watchdog
            query=True)
        vals = r.values
        pos = vals[moteus.Register.POSITION]
        vel = vals[moteus.Register.VELOCITY]
        peak = max(peak, abs(vals[moteus.Register.TORQUE]))
        if vals[moteus.Register.FAULT]:
            raise RuntimeError(
                f"fault {vals[moteus.Register.FAULT]} "
                f"(mode {vals[moteus.Register.MODE]})")
        if abs(pos - target) < POS_TOL and abs(vel) < VEL_TOL:
            return time.monotonic() - t0, peak
        if time.monotonic() - t0 > MOVE_TIMEOUT:
            raise RuntimeError(
                f"didn't arrive: at {pos:.4f}, target {target:.4f}")
        await asyncio.sleep(0.01)


async def main():
    c = moteus.Controller(id=1)
    await c.set_stop()                 # also clears an old fault or timeout
    await c.set_output_exact(position=0.0)     # call this spot 0, like homing will
    r = await c.query()
    start = r.values[moteus.Register.POSITION]
    print(f"Start position {start:.4f} rev, "
          f"supply {r.values[moteus.Register.VOLTAGE]:.1f} V")
    print("Starting in 3 s. Watch which way the first move turns.")
    await asyncio.sleep(3)

    try:
        for v, a in STEPS:
            out_s, out_tq = await move(c, start + MOVE_REV, v, a)
            back_s, back_tq = await move(c, start, v, a)
            print(f"v={v:>2} a={a:>3}:  "
                  f"out {out_s * 1000:4.0f} ms, back {back_s * 1000:4.0f} ms, "
                  f"predicted {predicted_time(MOVE_REV, v, a) * 1000:4.0f} ms, "
                  f"peak torque {max(out_tq, back_tq):.2f} N*m")
            await asyncio.sleep(1)
    finally:
        await c.set_stop()
        print("Stopped.")


if __name__ == "__main__":
    asyncio.run(main())