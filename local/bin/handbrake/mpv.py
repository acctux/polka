#!/usr/bin/env python3

import re
import subprocess

URL_RE = re.compile(
    r"""https?://(?:www\.|m\.)?(?:youtube\.com|youtu\.be|twitch\.tv)/[^\s<>"']+""",
    re.IGNORECASE,
)


def main() -> int:
    listed = subprocess.run(
        ["cliphist", "list"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()[:3]

    for entry in listed:
        if not URL_RE.search(entry):
            continue

        decoded = subprocess.run(
            ["cliphist", "decode"],
            input=entry + "\n",
            capture_output=True,
            text=True,
            check=True,
        ).stdout

        if match := URL_RE.search(decoded):
            url = match.group().rstrip(".,;:!?)]}")
            print(f"Launching: {url}")
            subprocess.Popen(["mpv", url], start_new_session=True)
            return 0

    print("No YouTube or Twitch URL found in the last three clipboard items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
