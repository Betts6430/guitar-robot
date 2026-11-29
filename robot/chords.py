# Chord name -> frets from low E to high e. X means don't play that string.
X = None

CHORDS = {
    "C":  (X, 3, 2, 0, 1, 0),
    "A":  (X, 0, 2, 2, 2, 0),
    "G":  (3, 2, 0, 0, 0, 3),
    "E":  (0, 2, 2, 1, 0, 0),
    "D":  (X, X, 0, 2, 3, 2),
    "Am": (X, 0, 2, 2, 1, 0),
    "Em": (0, 2, 2, 0, 0, 0),
    "Dm": (X, X, 0, 2, 3, 1),
    "A7": (X, 0, 2, 0, 2, 0),
    "B7": (X, 2, 1, 2, 0, 2),
    "C7": (X, 3, 2, 3, 1, 0),
    "D7": (X, X, 0, 2, 1, 2),
    "E7": (0, 2, 0, 1, 0, 0),
    "G7": (3, 2, 0, 0, 0, 1),
    "F":  (1, 3, 3, 2, 1, 1),
    "Bm": (X, 2, 4, 4, 3, 2),

    # Wonderwall: ring and pinky stay on fret 3 of B and high e
    "Em7":      (0, 2, 2, 0, 3, 3),
    "G-anchor": (3, 2, 0, 0, 3, 3),   # G played Wonderwall-style
    "Dsus4":    (X, X, 0, 2, 3, 3),
    "A7sus4":   (X, 0, 2, 0, 3, 3),
    "Cadd9":    (X, 3, 2, 0, 3, 3),

    # Zombie, closer to the record (fit the same 7 solenoids)
    "Cmaj7":    (X, 3, 2, 0, 0, 0),
    "G6":       (3, 2, 0, 0, 0, 0),
    "Dsus2":    (X, X, 0, 2, 3, 0),
}
