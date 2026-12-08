#!/usr/bin/env python3

import re
import subprocess
import sys
from pathlib import Path

HYPR_MONITOR_CONF = Path.home() / ".config" / "hypr" / "hyprland" / "monitor.lua"


def update_monitor(config: Path, hz: str) -> bool:
    """Update eDP-1's mode; return True if the config changed."""
    lines = config.read_text(encoding="utf-8").splitlines()

    for i, line in enumerate(iterable=lines):
        if 'output = "eDP-1"' not in line:
            continue

        mode_index: int = i + 1
        if mode_index >= len(lines) or "mode" not in lines[mode_index]:
            raise ValueError("Could not find the eDP-1 mode line")

        current_hz = re.search(pattern=r"@(\d+)Hz", string=lines[mode_index])
        if current_hz and current_hz.group(1) == hz:
            return False

        lines[mode_index] = f'\tmode = "1920x1200@{hz}Hz",'
        config.write_text(data="\n".join(lines) + "\n", encoding="utf-8")
        return True

    raise ValueError("eDP-1 monitor not found")


def main(config: Path = HYPR_MONITOR_CONF) -> None:
    if len(sys.argv) != 3 or not sys.argv[2].isdigit():
        print(f"Usage: {Path(sys.argv[0]).name} <profile> <hz>", file=sys.stderr)
        sys.exit(2)

    profile, hz = sys.argv[1:]

    try:
        subprocess.run(["tuned-adm", "profile", profile], check=True)

        if update_monitor(config, hz):
            subprocess.run(["hyprctl", "reload"], check=True)
        else:
            print("Hz unchanged; no edit or reload needed.")

    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"Failed: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
