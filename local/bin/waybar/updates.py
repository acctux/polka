#!/usr/bin/env python3

import json
import re
import subprocess
import time
from pathlib import Path

SKIP_WORDS = ["haskell", "python"]
MAX_TOOLTIP = 24
THRESHOLD = 25
YELLOW = 50
RED = 100


def filter_skipped_packages(pkgs: list[str], skip_words: list[str]) -> list[str]:
    filtered_pkgs = []
    seen_words = set()

    for pkg in pkgs:
        matching_word = None
        for word in skip_words:
            if pkg.startswith(word):
                matching_word = word
                break

        if matching_word is None:
            filtered_pkgs.append(pkg)
        elif matching_word not in seen_words:
            filtered_pkgs.append(matching_word)
            seen_words.add(matching_word)

    return filtered_pkgs


def get_updates(skip_words: list[str]) -> list[str]:
    while Path("/var/lib/pacman/db.lck").exists():
        time.sleep(1)

    pkgs = []
    try:
        output = subprocess.check_output(["checkupdates"], text=True)
        for line in output.splitlines():
            clean_line = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
            pkgs.append(clean_line.split()[0])

        return filter_skipped_packages(pkgs, skip_words)
    except subprocess.CalledProcessError:
        return pkgs


def get_tooltip(packages: list[str], max_lines: int) -> str:
    tooltip_lines = []

    for pkg in packages[:max_lines]:
        tooltip_lines.append(f"•{pkg}\t")

    remaining = len(packages) - len(tooltip_lines)
    if remaining > 0:
        tooltip_lines.append(f"+{remaining} more\t")

    return "\n".join(tooltip_lines)


def get_class(num_updates: int, yellow: int, red: int) -> str:
    if num_updates > red:
        return "red"
    if num_updates > yellow:
        return "yellow"
    return ""


def main(
    min_notify: int = THRESHOLD,
    yellow: int = YELLOW,
    red: int = RED,
    max_tooltip: int = MAX_TOOLTIP,
    skip_words: list[str] = SKIP_WORDS,
) -> None:
    pkgs = get_updates(skip_words)
    num_updts = len(pkgs)

    if num_updts < min_notify:
        print(json.dumps({"text": ""}))
        return

    tooltip = get_tooltip(pkgs, max_tooltip)
    way_cls = get_class(num_updts, yellow, red)
    print(json.dumps({"text": num_updts, "tooltip": tooltip, "class": way_cls}))


if __name__ == "__main__":
    main()
