#!/usr/bin/env python3

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

WAYBAR_SIGNAL = 9
BASE = Path.home() / ".local" / "bin"


@dataclass
class FavConf:
    icon: str
    desc: str
    script_path: Path

    @property
    def way_print(self) -> dict:
        return {
            "text": self.icon,
            "tooltip": f"{self.desc}\t",
        }


COMMANDS = [
    FavConf(
        icon="󰅍",
        desc="Clipboard",
        script_path=BASE / "clipboard" / "clippy.py",
    ),
    FavConf(
        icon="󰃽",
        desc="Launch Stream",
        script_path=BASE / "handbrake" / "mpv.py",
    ),
    FavConf(
        icon="󰚝",
        desc="Folders",
        script_path=BASE / "folders" / "foldermenu.py",
    ),
    FavConf(
        icon="󰩬",
        desc="Screenshots",
        script_path=BASE / "screenshots" / "screenshot_menu.py",
    ),
    FavConf(
        icon="󰐳",
        desc="QR",
        script_path=BASE / "qr" / "qrmenu.sh",
    ),
    FavConf(
        icon="",
        desc="Wine",
        script_path=BASE / "wine" / "winemenu.sh",
    ),
    FavConf(
        icon="󰊿",
        desc="Translate",
        script_path=BASE / "translate" / "translator.py",
    ),
]


def main():
    INDEX_FILE = Path("/dev/shm/fav_index")
    action = sys.argv[1] if len(sys.argv) > 1 else None
    len_commands = len(COMMANDS)
    try:
        idx = int(INDEX_FILE.read_text().strip()) % len_commands
    except (FileNotFoundError, ValueError):
        idx = 0
    if action is None:
        print(json.dumps(COMMANDS[idx].way_print))
    elif action in ("up", "down"):
        step = 1 if action == "up" else -1
        new_idx = (idx + step) % len_commands
        INDEX_FILE.write_text(str(new_idx))
        subprocess.run(
            [
                "pkill",
                f"-RTMIN+{WAYBAR_SIGNAL}",
                "waybar",
            ],
            capture_output=True,
            check=True,
        )
    elif action == "exec":
        subprocess.Popen(
            [str(COMMANDS[idx].script_path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


if __name__ == "__main__":
    main()
