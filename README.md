# asus-kbd-backlight-daemon

Auto-off keyboard backlight daemon for ASUS laptops. Turns on when you type, turns off after 5 seconds of inactivity — like Windows behavior.

## Features

- **Auto-off** — backlight turns off after 5s idle (configurable)
- **3 brightness levels** — low (1), medium (2), high (3)
- **Lightweight** — Python, no dependencies, runs as systemd service

## Usage

```bash
sudo python3 kbd-backlight-daemon.py 2           # medium brightness
sudo python3 kbd-backlight-daemon.py 1 -t 10     # low, 10s timeout
```

## Install as system service

```bash
sudo cp kbd-backlight.service /etc/systemd/system/
sudo systemctl enable --now kbd-backlight
```

## Change brightness later

```bash
sudo sed -i 's/daemon.py 2/daemon.py 3/' /etc/systemd/system/kbd-backlight.service
sudo systemctl daemon-reload && sudo systemctl restart kbd-backlight
```
