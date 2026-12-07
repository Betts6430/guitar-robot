# Numbers you'll tune. Put measured values from the test rig here.

PRESS_S = 0.12     # chords fire this long before their beat: >= 50 ms ahead of the strum's early start
LEAD_IN_S = 1.0    # quiet time before the first beat so the first chord can settle

DEFAULT_SONG = "songs/demo.txt"

GRID_FRETS = (1, 2, 3, 4)   # the stationary grid covers frets 1-4

# Which GPIO number drives the solenoid at (string, fret).
# Strings: 0 = low E, 1 = A, 2 = D, 3 = G, 4 = B, 5 = high e.
# Add a line each time you wire a solenoid.
PIN_MAP = {
    (0, 3): 22,   # low E, fret 3 -> GPIO22, Pi pin 15 (E3)
    (1, 2): 24,   # A, fret 2     -> GPIO24, Pi pin 18 (A2)
    (1, 3): 27,   # A, fret 3     -> GPIO27, Pi pin 13 (A3)
    (2, 2): 23,   # D, fret 2     -> GPIO23, Pi pin 16 (D2)
    (3, 2): 17,   # G, fret 2     -> GPIO17, Pi pin 11 (G2)
}
# GPIO 25 is now the start button and GPIO 18 the servo: never put them in PIN_MAP.

# Held down all the time by the felt under the guide plate, not by solenoids.
CLAMPED = {(4, 3), (5, 3)}   # B and high e, fret 3

# Hit-and-hold: full power to pull the plunger in, then less to keep it there.
HIT_S = 0.05       # seconds at full power
HOLD_DUTY = 0.65   # fraction of full power while held
PWM_HZ = 1000      # keep at 1000 or below: the 1N4007 is too slow for faster PWM

START_BUTTON_PIN = 25   # to ground, internal pull-up

# ---- Pick hand: numbers you choose ----
# What jog.py measures on the guitar (direction sign, travel limits, string
# positions, servo angles) goes in robot/pick_config.json instead.
PICK_MOTOR_ID = 1
MM_PER_REV = 94.25      # 15 mm drum radius: 2 * pi * 15
OVERSHOOT_MM = 4.0      # how far past the outer string a stroke goes
STRUM_V = 9.0           # rev/s    bench, bare motor: 0.53 rev in ~160 ms at 9 / 150
STRUM_A = 150.0         # rev/s^2  (12 / 300 took ~130 ms if the tempo needs it)
JOG_V = 1.0             # rev/s
JOG_A = 10.0            # rev/s^2
JOG_TORQUE = 0.3        # N*m
MAX_TORQUE = 0.5        # N*m, keeps the line far below its breaking load
ARRIVE_MM = 1.0         # close enough to count as arrived (cogging leaves up to 0.5 mm)
MOVE_TIMEOUT_S = 3.0
LIFT_SETTLE_S = 0.08    # servo time after a lift change (measure it on the guitar)

# Timing the schedule plans with (tune on Monday)
STRUM_LEAD_S = 0.06     # strums start this early so the pick crosses the middle strings on the beat
STROKE_S = 0.17         # one stroke, start to settled
READY_S = 0.33          # lift + lifted move to the next start + lower
