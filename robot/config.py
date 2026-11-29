# Numbers you'll tune. Put measured values from the test rig here.

PRESS_S = 0.08     # seconds from solenoid on to string pressed (sim guess, measure it)
LEAD_IN_S = 1.0    # quiet time before the first beat so the first chord can settle

DEFAULT_SONG = "songs/demo.txt"

GRID_FRETS = (1, 2, 3, 4)   # the stationary grid covers frets 1-4

# Which GPIO number drives the solenoid at (string, fret).
# Strings: 0 = low E, 1 = A, 2 = D, 3 = G, 4 = B, 5 = high e.
# Add a line each time you wire a solenoid.
PIN_MAP = {
    (0, 3): 22,   # low E, fret 3   -> GPIO22
    (1, 2): 24,   # A, fret 2       -> GPIO24
    (1, 3): 27,   # A, fret 3       -> GPIO27
    (2, 2): 23,   # D, fret 2       -> GPIO23
    (3, 2): 17,   # G, fret 2       -> GPIO17
    (4, 3): 25,   # B, fret 3       -> GPIO25
    (5, 3): 18,   # high e, fret 3  -> GPIO18
}
