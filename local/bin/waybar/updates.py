#!/usr/bin/env python3

import json
import subprocess
import time
from pathlib import Path

KEYWORDS = ["linux-", "python-", "nvidia-", "fuse", "systemd"]
MAX_TOOLTIP_LINES = 24
THRESHOLD = 50
THRESHOLD_YELLOW = 75
THRESHOLD_RED = 100


def get_updates() -> list[str]:
    while Path("/var/lib/pacman/db.lck").exists():
        time.sleep(1)
    try:
        output = subprocess.check_output(
            ["checkupdates"],
            text=True,
        ).splitlines()
        return [line.split()[0] for line in output]
    except subprocess.CalledProcessError:
        return []


def generate_tooltip(packages: list, max_lines: int, keywords: list) -> str:
    tooltip_lines = []
    for pkg in packages:
        if any(kw in pkg for kw in keywords):
            continue
        if len(tooltip_lines) < max_lines:
            tooltip_lines.append(f"•{pkg}")
    remaining = len(packages) - len(tooltip_lines)
    if remaining > 0:
        tooltip_lines.append(f"+{remaining} more")
    return "\n".join(tooltip_lines)


def get_css_class(threshold_yellow: int, threshold_red: int, updates: int) -> str:
    css_class = ""
    if updates > threshold_yellow:
        css_class = "yellow"
    elif updates > threshold_red:
        css_class = "red"
    return css_class


def main(
    min_threshold: int = THRESHOLD,
    yellow_threshold: int = THRESHOLD_YELLOW,
    red_threshold: int = THRESHOLD_RED,
    max_tooltip_lines: int = MAX_TOOLTIP_LINES,
    skip_keywords: list[str] = KEYWORDS,
):
    packages = get_updates()
    num_updates = len(packages)

    if num_updates < min_threshold:
        print(json.dumps({"text": ""}))
        return

    css_class = get_css_class(yellow_threshold, red_threshold, num_updates)
    tooltip = generate_tooltip(packages, max_tooltip_lines, skip_keywords)
    waybar_dict = {"text": str(num_updates), "tooltip": tooltip, "class": css_class}
    print(json.dumps(waybar_dict))


if __name__ == "__main__":
    main()
