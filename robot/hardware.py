"""The parts that move. Both classes have the same five methods,
so play.py works with either one. Every method returns at once:
play.py's timeline must never wait on the hardware."""
import time
import threading

from robot import config


class DryRunHardware:
    """Prints instead of moving, so the whole program runs on your laptop."""

    def __init__(self):
        self.start = time.perf_counter()

    def say(self, text):
        print(f"{time.perf_counter() - self.start:6.2f} s  {text}")

    def press(self, string, fret):
        self.say(f"press   string {string} fret {fret}")

    def release(self, string, fret):
        self.say(f"release string {string} fret {fret}")

    def strum(self, direction, low, high):
        self.say(f"strum   {direction} strings {low}-{high}")

    def ready(self, direction, low, high):
        self.say(f"ready   {direction} strings {low}-{high} (lifted)")

    def all_off(self):
        self.say("all off")


class PiHardware:
    """Solenoids through MOSFETs on the GPIO pins, with hit-and-hold:
    full power for config.HIT_S to pull the plunger in, then
    config.HOLD_DUTY to keep it there with less heat and current.
    Positions without a solenoid (the felt-clamped ones) are skipped.
    Strums go to the pick hand (robot/pick.py) when there is one."""

    def __init__(self, pin_map, pick=None):
        from gpiozero import PWMOutputDevice   # only installed on the Pi
        self.solenoids = {}
        for position, pin in pin_map.items():
            self.solenoids[position] = PWMOutputDevice(pin, frequency=config.PWM_HZ)
        self.timers = {}               # position -> timer that will drop it to hold
        self.lock = threading.Lock()   # press, release and the timers take turns
        self.pick = pick               # a PickHand, or None to run the chord hand alone

    def press(self, string, fret):
        position = (string, fret)
        if position not in self.solenoids:
            return                     # held by the felt, no solenoid to fire
        with self.lock:
            self._cancel(position)
            self.solenoids[position].value = 1.0
            timer = threading.Timer(config.HIT_S, lambda: self._hold(position, timer))
            self.timers[position] = timer
            timer.start()

    def _hold(self, position, timer):
        with self.lock:
            if self.timers.get(position) is not timer:
                return                 # released or pressed again since: leave it
            del self.timers[position]
            self.solenoids[position].value = config.HOLD_DUTY

    def release(self, string, fret):
        position = (string, fret)
        if position not in self.solenoids:
            return
        with self.lock:
            self._cancel(position)
            self.solenoids[position].off()

    def _cancel(self, position):
        timer = self.timers.pop(position, None)
        if timer is not None:
            timer.cancel()

    def strum(self, direction, low, high):
        if self.pick is None:
            print("strum", direction, low, high)
        else:
            self.pick.strum(direction, low, high)

    def ready(self, direction, low, high):
        if self.pick is not None:
            self.pick.ready(direction, low, high)

    def all_off(self):
        with self.lock:
            for position in list(self.timers):
                self._cancel(position)
            for solenoid in self.solenoids.values():
                solenoid.off()
        if self.pick is not None:
            self.pick.stop()           # motor stopped, pick lifted clear