#!/usr/bin/env python3
"""
Keyboard backlight daemon for ASUS laptops.
Turns on backlight on keypress, auto-off after 5 seconds of inactivity.

Brightness levels: 0=off, 1=low, 2=medium, 3=high
"""

import os
import sys
import struct
import select
import threading
import signal
import argparse

KBD_DEVICE = "/dev/input/by-path/platform-i8042-serio-0-event-kbd"
BACKLIGHT_PATH = "/sys/class/leds/asus::kbd_backlight/brightness"
TIMEOUT = 5
BRIGHTNESS = 2

EVENT_FORMAT = "llHHi"
EVENT_SIZE = struct.calcsize(EVENT_FORMAT)

EV_KEY = 0x01


def set_brightness(level):
    try:
        with open(BACKLIGHT_PATH, "w") as f:
            f.write(str(level))
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


class BacklightDaemon:
    def __init__(self, brightness=2, timeout=5):
        self.brightness = brightness
        self.timeout = timeout
        self.timer = None
        self.lock = threading.Lock()
        self.running = True

    def reset_timer(self):
        with self.lock:
            if self.timer:
                self.timer.cancel()
            self.timer = threading.Timer(self.timeout, self.turn_off)
            self.timer.daemon = True
            self.timer.start()

    def turn_on(self):
        set_brightness(self.brightness)
        self.reset_timer()

    def turn_off(self):
        with self.lock:
            set_brightness(0)
            self.timer = None

    def run(self):
        if not os.path.exists(KBD_DEVICE):
            print(f"Keyboard device not found: {KBD_DEVICE}", file=sys.stderr)
            sys.exit(1)

        fd = os.open(KBD_DEVICE, os.O_RDONLY)
        poll = select.poll()
        poll.register(fd, select.POLLIN)

        print(f"Keyboard backlight daemon started")
        print(f"  Timeout: {self.timeout}s | Brightness: {self.brightness}")
        print("Press Ctrl+C to stop")

        while self.running:
            events = poll.poll(100)
            for _ in events:
                data = os.read(fd, EVENT_SIZE * 64)
                for i in range(0, len(data), EVENT_SIZE):
                    if i + EVENT_SIZE > len(data):
                        break
                    ev = struct.unpack_from(EVENT_FORMAT, data, i)
                    ev_type, ev_code, ev_value = ev[2], ev[3], ev[4]
                    if ev_type == EV_KEY and ev_value == 1:
                        self.turn_on()

        poll.unregister(fd)
        os.close(fd)

    def stop(self):
        self.running = False
        with self.lock:
            if self.timer:
                self.timer.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ASUS keyboard backlight daemon")
    parser.add_argument("brightness", nargs="?", type=int, default=BRIGHTNESS, choices=[1, 2, 3],
                        help="Brightness level (1=low, 2=medium, 3=high)")
    parser.add_argument("-t", "--timeout", type=int, default=TIMEOUT,
                        help="Auto-off timeout in seconds (default: 5)")
    args = parser.parse_args()

    daemon = BacklightDaemon(brightness=args.brightness, timeout=args.timeout)

    def signal_handler(sig, frame):
        print("\nShutting down...")
        daemon.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    daemon.run()
