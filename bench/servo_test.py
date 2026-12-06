#!/usr/bin/env python3
"""servo_test.py: MG996R lift servo on GPIO 18, hardware PWM (Pi 5).

Needs `dtoverlay=pwm` in /boot/firmware/config.txt (GPIO 18 = pwmchip0, channel 2).
Type an angle (-90..90) and press Enter; blank shows the current one;
q quits, centres the servo and releases it.

Run from the repo root, without sudo:  python -m bench.servo_test
"""
import time
from robot.hwservo import HwServo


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