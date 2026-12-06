Go to https://betts6430.github.io/guitar-robot/sim/ to check the sim out


# guitar-robot

Robot guitar, Phase 1: play chord charts with a stationary solenoid grid
and a pick hand. Runs on a Raspberry Pi 5.

## How it fits together

```
songs/wonderwall.txt --parse--> Song (events) --arrange--> checked --schedule--> Actions --play--> hardware
```

| File | Stage | Status |
| --- | --- | --- |
| `robot/config.py` | Timings, GPIO pins, pick settings you choose | Done, numbers to tune |
| `robot/chords.py` | Chord name -> frets | Done |
| `robot/parse.py` | Chord chart text -> events | Done |
| `robot/arrange.py` | Check every chord fits the wired grid and the felt clamp | Done |
| `robot/schedule.py` | Events in beats -> actions in seconds | Done; pick timing (`ready` actions, `check_pick`) in progress |
| `robot/play.py` | Command line + timing loop | Done |
| `robot/hardware.py` | Dry-run and Pi backends | Done; strums go to the pick hand |
| `robot/hwservo.py` | Lift servo through the Pi 5's hardware PWM | Done |
| `robot/pick.py` | Pick hand: moteus capstan drive + lift | In progress |
| `robot/pick_config.json` | Pick calibration measured on the guitar | Written by `robot/jog.py` |
| `tests/` | Checks the rules in each file's docstring | Pick timing tests fail until `schedule.py` is done |
| `bench/` | One-off hardware tests | Done |

Each file starts with its rules in the docstring, and the tests check
exactly those rules.

## Running it

From the repo root, inside the venv:

```
python -m robot.play --dry-run songs/wonderwall.txt   print instead of moving (works on a laptop)
python -m robot.play --list songs/wonderwall.txt      print every event and action
python -m robot.play --no-pick songs/wonderwall.txt   chord hand only
python -m robot.play --home --button songs/wonderwall.txt
                                                      home the pick, wait for the start button, play
pytest
```

Bench tests: `python -m bench.servo_test`, `python bench/bringup.py`.

## Hardware

- **Chord hand:** 5 uxcell JF-0826B 12 V solenoids (A2, D2, G2, A3, E3)
  switched by IRLB8721 MOSFETs with hit-and-hold PWM, plus a felt clamp that
  holds B and high e at fret 3. Pins are in `robot/config.py`.
- **Pick hand:** an mj5208 motor with a moteus r4.11 controller (24 V, USB
  to CAN-FD through an mjcanfd-usb-1x) turns a 15 mm drum that pulls the
  carriage along a steel bar on braided line. An MG996R servo on GPIO 18
  tips the pick up and down. It needs `dtoverlay=pwm` in
  `/boot/firmware/config.txt`.
- **Start button:** GPIO 25 to ground.
- **Power order:** boot the Pi before switching on the 12 V; unplug the 12 V
  first.

## Choices already made (change them if you disagree)

- Strings are 0-5 from low E to high e, like a chord chart (`x32010` = C).
- Beats count from 0. Bar 1 starts at beat 0.0.
- A strum covers the lowest played string up to high e, so x strings are
  skipped. No muting actuator.
- A Mute releases every finger.
- New chords are pressed `PRESS_S` before their beat. Strums start
  `STRUM_LEAD_S` before it, so the pick crosses the middle strings on the beat.
- The pick never crosses a string outside its chord: a stroke drops a
  string instead, and two strokes the same way get a lifted `ready` move
  between them.
