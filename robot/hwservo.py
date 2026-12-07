import os
import time

CHIP = 0          # /sys/class/pwm/pwmchip0 (the ...98000.pwm one)
CHANNEL = 2       # GPIO 18 on the Pi 5

class HwServo:
    """Servo through the Pi 5's hardware PWM (sysfs)."""
    PERIOD_NS = 20_000_000                  # 50 Hz

    def __init__(self, chip=CHIP, channel=CHANNEL, min_us=500, max_us=2500, angle=0.0):
        base = f"/sys/class/pwm/pwmchip{chip}"
        self.ch = f"{base}/pwm{channel}"
        if not os.path.isdir(self.ch):
            self._w(f"{base}/export", channel)
            time.sleep(0.2)                 # let the new files' permissions settle
        self.min_us, self.max_us = min_us, max_us
        self._w(f"{self.ch}/period", self.PERIOD_NS)
        self.set_angle(angle)               # where the servo goes when the pulses start
        self._w(f"{self.ch}/enable", 1)

    def _w(self, path, value):
        with open(path, "w") as f:
            f.write(str(value))

    def set_angle(self, deg):
        """Move to deg (clamped to -90..90). Returns the pulse in us."""
        deg = max(-90.0, min(90.0, deg))
        us = self.min_us + (deg + 90) / 180 * (self.max_us - self.min_us)
        self._w(f"{self.ch}/duty_cycle", int(us * 1000))
        self.angle = deg
        return us

    def release(self):
        """Stop the pulses; the servo goes limp."""
        self._w(f"{self.ch}/enable", 0)