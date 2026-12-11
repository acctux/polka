#!/usr/bin/env python3

import json
import subprocess
import time
from pathlib import Path

MAX_TOOLTIP = 24
THRESHOLD = 25
YELLOW = 50
RED = 100


def get_updates() -> list[str]:
    while Path("/var/lib/pacman/db.lck").exists():
        time.sleep(1)
    pkgs = []
    try:
        for line in subprocess.check_output(["checkupdates"], text=True).splitlines():
            pkgs.append(line.split()[0])
        return pkgs
    except subprocess.CalledProcessError:
        return pkgs


def get_tooltip(packages: list, max_lines: int) -> str:
    tooltip_lines = []
    for pkg in packages:
        if len(tooltip_lines) < max_lines:
            tooltip_lines.append(f"•{pkg}")
    remaining = len(packages) - len(tooltip_lines)
    if remaining > 0:
        tooltip_lines.append(f"+{remaining} more")
    return "\n".join(tooltip_lines)


def get_class(yellow: int, red: int, num_updates: int) -> str:
    css_class = ""
    if num_updates > yellow:
        css_class = "yellow"
    elif num_updates > red:
        css_class = "red"
    return css_class


def main(
    min_notify: int = THRESHOLD,
    yellow: int = YELLOW,
    red: int = RED,
    max_tooltip: int = MAX_TOOLTIP,
):
    packages = get_updates()
    num_updates = len(packages)

    if num_updates < min_notify:
        print(json.dumps({"text": ""}))
        return

    print(
        json.dumps(
            {
                "text": num_updates,
                "tooltip": get_tooltip(packages, max_tooltip),
                "class": get_class(yellow, red, num_updates),
            }
        )
    )


if __name__ == "__main__":
    main()
