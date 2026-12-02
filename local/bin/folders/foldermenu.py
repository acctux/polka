#!/usr/bin/env python3

import subprocess
import tempfile
from pathlib import Path

HOME = Path.home()
DESKTOP = HOME / "Desktop"
PLAIN_DIR = DESKTOP / "Decrypted"
LOCKED_DIR = DESKTOP / "Private"
FUZZEL_CONFIG = HOME / ".config" / "fuzzel" / "waybar.ini"
UNLOCKED_ICON = Path(
    "/usr/share/icons/WhiteSur-dark/places/scalable/folder-unlocked.svg"
)
FOLDERS = {
    "󱧶 Documents": DESKTOP / "Documents",
    "󰉍 Downloads": DESKTOP / "Downloads",
    " Videos": DESKTOP / "Videos",
    "󰉏 Pictures": DESKTOP / "Pictures",
    "󱧼 Projects": DESKTOP / "Projects",
    " Etc": Path("/etc"),
}
VAULT_LABELS = {
    False: "󰉑 Unlock Vault",
    True: "󰉐 Lock Vault",
}


def manage_vault(
    mounted: bool,
    plain_dir: Path,
    unlocked_icon: Path,
    locked_dir: Path,
) -> None:
    if mounted:
        subprocess.run(
            ["fusermount3", "-u", str(plain_dir)],
            check=True,
        )
        plain_dir.rmdir()
    else:
        result = subprocess.run(
            [
                "zenity",
                "--password",
                "--title=Enter gocryptfs password",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            return
        cryptpass = result.stdout.strip()
        plain_dir.mkdir(parents=True, exist_ok=True)
        if unlocked_icon.exists():
            subprocess.run(
                [
                    "gio",
                    "set",
                    str(plain_dir),
                    "metadata::custom-icon",
                    unlocked_icon.as_uri(),
                ],
                check=False,
                stderr=subprocess.DEVNULL,
            )
        with tempfile.NamedTemporaryFile(mode="w") as password_file:
            password_file.write(cryptpass)
            password_file.flush()
            subprocess.run(
                [
                    "gocryptfs",
                    str(locked_dir),
                    str(plain_dir),
                    "--passfile",
                    password_file.name,
                ],
                check=True,
            )
        subprocess.Popen(["xdg-open", str(plain_dir)])


def choose_folder(
    mounted: bool,
    fuzz_conf: Path,
    folders: dict[str, Path],
    vault_labels: dict[bool, str],
) -> str:
    options = [vault_labels[mounted], *folders]
    result = subprocess.run(
        [
            "fuzzel",
            "--dmenu",
            f"--width={max(map(len, options))}",
            f"--lines={len(options)}",
            "--config",
            str(fuzz_conf),
        ],
        input="\n".join(options),
        text=True,
        capture_output=True,
        check=False,
    )

    if result.returncode != 0:
        return ""

    return result.stdout.strip()


def show_menu() -> None:
    mounted = (
        subprocess.run(
            ["mountpoint", "-q", str(PLAIN_DIR)],
            check=False,
        ).returncode
        == 0
    )

    if selection := choose_folder(
        mounted,
        FUZZEL_CONFIG,
        FOLDERS,
        VAULT_LABELS,
    ):
        if selection in VAULT_LABELS.values():
            manage_vault(
                mounted,
                PLAIN_DIR,
                UNLOCKED_ICON,
                LOCKED_DIR,
            )
        elif selection in FOLDERS:
            subprocess.Popen(
                [
                    "xdg-open",
                    str(FOLDERS[selection]),
                ],
            )


if __name__ == "__main__":
    show_menu()
