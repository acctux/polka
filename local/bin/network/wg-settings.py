#!/usr/bin/env python3

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

CONFIG_DIR = Path("/etc/wireguard")

MTU_LINE = "MTU = 1350"
FIREWALL_RULES = (
    "PostUp = iptables -I OUTPUT ! -o %i -m mark ! --mark $(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT",
    "PreDown = iptables -D OUTPUT ! -o %i -m mark ! --mark $(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT",
    "PostUp = ip6tables -I OUTPUT ! -o %i -m mark ! --mark $(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT",
    "PreDown = ip6tables -D OUTPUT ! -o %i -m mark ! --mark $(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT",
)


def find_interface_header(lines: list[str]) -> int | None:
    for index, line in enumerate(lines):
        if re.fullmatch(r"^[ \t]*\[Interface\][ \t]*$", line.rstrip("\r\n")):
            return index
    return None


def update_config(path: Path, remove: bool = False) -> None:
    with path.open("r", encoding="utf-8", newline="") as file:
        content = file.read()

    lines = content.splitlines(keepends=True)
    targets = {MTU_LINE, *FIREWALL_RULES}

    if remove:
        updated_lines = [line for line in lines if line.strip() not in targets]

        if updated_lines == lines:
            print(f"No matching lines found: {path}")
            return

        with path.open("w", encoding="utf-8", newline="") as file:
            file.writelines(updated_lines)

        print(f"Removed matching lines: {path}")
        return

    existing = {line.strip() for line in lines}

    required = [MTU_LINE]
    srvc_enabled = subprocess.run(
        ["systemctl", "is-enabled", "--quiet", f"wg-quick@{path.stem}"],
        check=False,
    ).returncode

    if srvc_enabled != 0:
        required.extend(FIREWALL_RULES)

    missing = [line for line in required if line not in existing]
    if not missing:
        print(f"No changes needed: {path}")
        return

    header_index = find_interface_header(lines)
    if header_index is None:
        print(f"Skipping; no [Interface] section: {path}", file=sys.stderr)
        return

    newline = "\r\n" if "\r\n" in content else "\n"
    additions = [f"{line}{newline}" for line in missing]
    lines[header_index + 1 : header_index + 1] = additions

    with path.open("w", encoding="utf-8", newline="") as file:
        file.writelines(lines)

    print(f"Updated: {path}")


def main(config_dir: Path = CONFIG_DIR) -> int:
    parser = argparse.ArgumentParser(
        description="Add or remove configured lines in WireGuard configs."
    )
    parser.add_argument(
        "--remove",
        action="store_true",
        help="Remove the MTU and firewall lines instead of adding missing lines.",
    )
    args = parser.parse_args()

    if os.geteuid() != 0:
        print(f"Run with sudo: sudo python3 {sys.argv[0]}", file=sys.stderr)
        return 1

    for path in sorted(config_dir.glob("*.conf")):
        update_config(path, remove=args.remove)

    return 0


if __name__ == "__main__":
    sys.exit(main())
