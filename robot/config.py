# Numbers you'll tune. Put measured values from the test rig here.

PRESS_S = 0.08     # seconds from solenoid on to string pressed (sim guess, measure it)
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
