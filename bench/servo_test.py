#!/usr/bin/env python3
"""servo_test.py: MG996R lift servo on GPIO 18, hardware PWM (Pi 5).

Needs `dtoverlay=pwm` in /boot/firmware/config.txt (GPIO 18 = pwmchip0, channel 2).
Type an angle (-90..90) and press Enter; blank shows the current one;
q quits, centres the servo and releases it. Run without sudo.
"""
import os
import time

CHIP = 0          # /sys/class/pwm/pwmchip0 (the ...98000.pwm one)
CHANNEL = 2       # GPIO 18 on the Pi 5


class HwServo:
    """Servo through the Pi 5's hardware PWM (sysfs)."""
    PERIOD_NS = 20_000_000                  # 50 Hz

    def __init__(self, chip=CHIP, channel=CHANNEL, min_us=500, max_us=2500):
        base = f"/sys/class/pwm/pwmchip{chip}"
        self.ch = f"{base}/pwm{channel}"
        if not os.path.isdir(self.ch):
            self._w(f"{base}/export", channel)
            time.sleep(0.2)                 # let the new files' permissions settle
        self.min_us, self.max_us = min_us, max_us
        self._w(f"{self.ch}/period", self.PERIOD_NS)
        self.set_angle(0)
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


def main():
    servo = HwServo()
    print("Centred (1500 us). Type an angle, or q to quit.")
    try:
        while True:
            s = input("angle> ").strip()
            if s == "q":
                break
            if s:
                try:
                    us = servo.set_angle(float(s))
                except ValueError:
                    print("  not a number")
                    continue
            else:
                us = servo.min_us + (servo.angle + 90) / 180 * (servo.max_us - servo.min_us)
            print(f"  angle {servo.angle:.1f}, pulse {us:.0f} us")
    finally:
        servo.set_angle(0)
        time.sleep(0.3)                     # give it time to get back to centre
        servo.release()


if __name__ == "__main__":
    main()