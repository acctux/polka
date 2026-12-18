#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path.home() / "Desktop" / "Games" / "PC"


def initialize_wine(prefix_path: Path) -> None:
    prefix_path.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["WINEPREFIX"] = str(prefix_path)
    try:
        subprocess.run(["wineboot", "--init"], env=env, check=True)
        print(f"Created Wine prefix at {prefix_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error initializing Wine prefix: {e}")
        sys.exit(1)


def get_game_name() -> str:
    try:
        return subprocess.run(
            [
                "zenity",
                "--entry",
                "--title",
                "Game Name",
                "--text",
                "Enter directory name:",
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except subprocess.CalledProcessError as e:
        print(e)
        sys.exit(1)


def main(base_d: Path = BASE_DIR):
    if game_name := get_game_name():
        initialize_wine(base_d / game_name)


if __name__ == "__main__":
    main()
