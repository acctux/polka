#!/usr/bin/env python3
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

DATA_FILE = Path.home() / ".cache" / "emojis" / "emojis.json"
DATA_URL = "https://raw.githubusercontent.com/milesj/emojibase/master/packages/data/en/data.raw.json"
FUZZEL = ["fuzzel", "--dmenu", "--match-mode", "fzf", "--width=40"]


def download_data(data_url: str, data_file: Path):
    request = urllib.request.Request(
        data_url,
        headers={"User-Agent": "emoji-select"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read()

    json.loads(data)  # Validate before saving.
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_bytes(data)


def load_entries(data_url: str, data_file: Path):
    if not data_file.exists():
        download_data(data_url, data_file)

    with data_file.open(encoding="utf-8") as file:
        return json.load(file)


def search_text(item, parent=None):
    parent = parent or {}
    emoticons = item.get("emoticon", parent.get("emoticon", []))
    if isinstance(emoticons, str):
        emoticons = [emoticons]

    return " ".join(
        [
            item.get("label", ""),
            *item.get("tags", parent.get("tags", [])),
            *emoticons,
        ]
    ).strip()


def pick(fuzzel_cmd: list[str], items):
    try:
        result = subprocess.run(
            fuzzel_cmd,
            input="\n".join(f"{emoji}\t{text}" for emoji, text in items),
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        sys.exit("Error: fuzzel was not found.")

    if result.returncode != 0 or not result.stdout.strip():
        return None

    return result.stdout.rstrip("\n").split("\t", 1)[0]


def main(
    fuzzel_cmd: list[str] = FUZZEL,
    data_url: str = DATA_URL,
    data_file: Path = DATA_FILE,
):
    try:
        if "--update" in sys.argv[1:]:
            download_data(data_url, data_file)
            print(f"Updated emoji data: {DATA_FILE}")
            return

        entries = load_entries(data_url, data_file)
    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
        OSError,
    ) as error:
        sys.exit(f"Could not load emoji data: {error}")

    entries.sort(
        key=lambda entry: entry.get("label", "").startswith("regional indicator ")
    )

    entries_by_emoji = {
        entry["emoji"]: entry for entry in entries if entry.get("emoji", "").strip()
    }

    selected = pick(
        fuzzel_cmd,
        [(emoji, search_text(entry)) for emoji, entry in entries_by_emoji.items()],
    )
    if selected is None:
        return

    entry = entries_by_emoji.get(selected)
    if entry and entry.get("skins"):
        options = [(selected, f"{entry.get('label', '')} default")]
        options.extend(
            (skin["emoji"], search_text(skin, entry))
            for skin in entry["skins"]
            if skin.get("emoji", "").strip()
        )
        selected = pick(fuzzel_cmd, options)
        if selected is None:
            return

    try:
        subprocess.run(["wl-copy"], input=selected, text=True, check=True)
    except FileNotFoundError:
        sys.exit("Error: wl-copy was not found.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"wl-copy failed: {error}")


if __name__ == "__main__":
    main()
