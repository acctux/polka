#!/usr/bin/env python3

import argparse
import json
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

STATE_FILE = Path("/dev") / "shm" / "waybar_timer.json"
SIGNAL_NUM = 5
TIME_UNITS = [("second", "󰨀", 1), ("minute", "󰔛", 60), ("hour", "󱦟", 3600)]


@dataclass
class TimerState:
    unit_idx: int = 1
    target: int = 0
    paused_rem: int = 0


class WaybarTimer:
    def __init__(
        self,
        state_file: Path,
        signal: int,
        time_units: list[tuple[str, str, int]],
    ) -> None:
        self.state_file = state_file
        self.signal = signal
        self.time_units = time_units
        self.state = self._load()

    def _load(self) -> TimerState:
        try:
            config = json.loads(self.state_file.read_text(encoding="utf-8"))
            return TimerState(
                unit_idx=config.get("unit_idx", 1),
                target=config.get("target", 0),
                paused_rem=config.get("paused_rem", 0),
            )
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return TimerState()

    def _save(self) -> None:
        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.state_file.write_text(
                json.dumps(asdict(self.state), ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as error:
            print(f"[Error]: Failed writing state: {error}")

    def _remaining(self) -> int:
        if self.state.paused_rem > 0:
            return self.state.paused_rem
        return max(0, self.state.target - int(time.time()))

    def _notify(self, message: str) -> None:
        subprocess.run(
            [
                "notify-send",
                "-a",
                "Timer",
                "-i",
                "alarm-timer",
                message,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

    def _update_waybar(self) -> None:
        subprocess.run(["pkill", f"-RTMIN+{self.signal}", "waybar"], check=False)

    def _format_time_left(self, seconds: int) -> str:
        hours, remainder = divmod(max(0, seconds), 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def _parse_duration(self, text: str) -> int:
        if ":" in text:
            parts = text.split(":")
            if not all(part.isdigit() for part in parts):
                return 0
            values = list(map(int, parts))
            if len(values) == 2:
                return values[0] * 60 + values[1]
            if len(values) == 3:
                return values[0] * 3600 + values[1] * 60 + values[2]
            return 0

        tokens = re.findall(r"(\d+)([hms]?)", text)
        if not tokens or "".join(value + unit for value, unit in tokens) != text:
            return 0

        multipliers = {"h": 3600, "m": 60, "s": 1, "": 1}
        return sum(int(value) * multipliers[unit] for value, unit in tokens)

    def start(self) -> None:
        result = subprocess.run(
            [
                "zenity",
                "--entry",
                "--width=450",
                "--title=Timer",
                "--text=Duration (e.g., 25m, 1h30m, 90, 1:20:30)",
            ],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        if text := result.strip().lower():
            seconds = self._parse_duration(text)
            if seconds <= 0:
                return

            self.state.target = int(time.time()) + seconds
            self._save()
            self._notify(f"Started—{self._format_time_left(seconds)}")
            self._update_waybar()

    def clear(self) -> None:
        self.state_file.unlink(missing_ok=True)
        self._update_waybar()
        self._notify("Timer Cleared.")

    def toggle_pause(self) -> None:
        seconds = self._remaining()
        if seconds <= 0:
            self.clear()
            return

        if self.state.paused_rem:
            self.state.target = int(time.time()) + seconds
            self.state.paused_rem = 0
            message = f"Resumed — {self._format_time_left(seconds)}"
        else:
            self.state.paused_rem = seconds
            self.state.target = 0
            message = f"Paused — {self._format_time_left(seconds)}"

        self._save()
        self._notify(message)

    def adjust(self, step: int) -> None:
        seconds = max(
            0, self._remaining() + step * self.time_units[self.state.unit_idx][2]
        )

        if self.state.paused_rem:
            self.state.paused_rem = seconds
            self._save()
        else:
            self.state.target = int(time.time()) + seconds
            self._save()
        self._update_waybar()

    def cycle_unit(self) -> None:
        self.state.unit_idx = (self.state.unit_idx - 1) % len(self.time_units)
        self._save()
        self._notify(f"Scroll Mode: {self.time_units[self.state.unit_idx][0]}s")
        self._update_waybar()

    def print_status(self) -> None:
        if not self.state_file.exists():
            print(json.dumps({"text": ""}))
            return

        seconds = self._remaining()
        text = self._format_time_left(seconds)

        if self.state.paused_rem:
            way_dict = {
                "text": f"⏸ {text}",
                "tooltip": f"Paused\nRemaining: {text}\t",
                "class": "paused",
            }
        elif seconds <= 0:
            way_dict = {
                "text": "󰀨 DONE!",
                "tooltip": "Timer finished!",
                "class": "finished",
            }
            subprocess.Popen(
                [
                    "paplay",
                    "/usr/share/sounds/freedesktop/stereo/complete.oga",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            way_dict = {
                "text": f"{self.time_units[self.state.unit_idx][1]} {text}",
                "tooltip": f"Running\nRemaining: {text}\t",
                "class": "running",
            }

        print(json.dumps(way_dict, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    options = (
        "--status",
        "--start",
        "--stop",
        "--toggle",
        "--unit",
        "--up",
        "--down",
    )
    for option in options:
        parser.add_argument(option, action="store_true")
    args, _ = parser.parse_known_args()

    timer = WaybarTimer(STATE_FILE, SIGNAL_NUM, TIME_UNITS)

    if timer.state_file.exists():
        if args.status:
            timer.print_status()
        elif args.stop:
            timer.clear()
        elif args.toggle:
            timer.toggle_pause()
        elif args.unit:
            timer.cycle_unit()
        elif args.up:
            timer.adjust(1)
        elif args.down:
            timer.adjust(-1)
    elif args.start:
        timer.start()

    return 0


if __name__ == "__main__":
    main()
