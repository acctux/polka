#!/usr/bin/env python3

import asyncio
import logging
import subprocess
import sys
from pathlib import Path

from dbus_fast import Message, MessageType
from dbus_fast.aio import MessageBus

PHONE = Path.home() / "Phone"
ICON = Path("/usr/share/icons/WhiteSur-dark/places/scalable/folder-android.svg")
log = logging.getLogger("phone-toggle")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
)


def select_device() -> str:
    result = subprocess.run(
        ["kdeconnect-cli", "--list-available"],
        capture_output=True,
        text=True,
        check=True,
    )
    for line in result.stdout.splitlines():
        if line.startswith("- ") and ": " in line:
            device_id = line.split(": ", 1)[1].split(" on ", 1)[0].strip()
            if device_id:
                return device_id
    raise RuntimeError("No KDE Connect devices found.")


async def run(*args: str) -> tuple[int, str]:
    process = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    return process.returncode or 0, stderr.decode(errors="replace").strip()


async def call(bus: MessageBus, device_id: str, method: str):
    reply = await bus.call(
        Message(
            destination="org.kde.kdeconnect",
            path=f"/modules/kdeconnect/devices/{device_id}/sftp",
            interface="org.kde.kdeconnect.device.sftp",
            member=method,
        )
    )
    if reply.message_type == MessageType.ERROR:
        detail = reply.body[0] if reply.body else "Unknown D-Bus error"
        raise RuntimeError(f"{method} failed: {detail}")
    return reply.body


async def mount_path(bus: MessageBus, device_id: str) -> Path:
    body = await call(bus, device_id, "mountPoint")
    if not body or not isinstance(body[0], str):
        raise RuntimeError(f"Unexpected mountPoint response: {body!r}")
    return Path(body[0])


async def mount(bus: MessageBus, device_id: str) -> None:
    await call(bus, device_id, "mountAndWait")

    path = await mount_path(bus, device_id)
    await asyncio.sleep(0.5)
    if not path.is_mount():
        raise RuntimeError(f"KDE Connect mount not found: {path}")

    body = await call(bus, device_id, "getDirectories")
    if not body or not isinstance(body[0], dict):
        raise RuntimeError(f"Unexpected getDirectories response: {body!r}")

    PHONE.mkdir(parents=True, exist_ok=True)
    for remote_path, value in body[0].items():
        label = value.value
        if not label or Path(label).name != label or label in {".", ".."}:
            raise RuntimeError(f"Unsafe storage label: {label!r}")
        (PHONE / label).symlink_to(remote_path, target_is_directory=True)

    if ICON.exists():
        code, error = await run(
            "gio", "set", str(PHONE), "metadata::custom-icon", ICON.as_uri()
        )
        if code:
            log.warning("Could not set folder icon: %s", error)
    else:
        log.warning("Icon not found: %s", ICON)

    log.info("Mounted %s; links are in %s", device_id, PHONE)


async def unmount(bus: MessageBus, device_id: str) -> None:
    path = await mount_path(bus, device_id)
    try:
        await call(bus, device_id, "unmount")
    except RuntimeError:
        log.exception("D-Bus unmount failed")

    if path.is_mount():
        code, error = await run("fusermount3", "-u", str(path))
        if code and path.is_mount():
            raise RuntimeError(error or "fusermount3 failed")

    if path.is_mount():
        raise RuntimeError(f"Mount is still active: {path}")

    if PHONE.is_dir() and not PHONE.is_symlink():
        for item in PHONE.iterdir():
            if item.is_symlink():
                item.unlink()
        try:
            PHONE.rmdir()
        except OSError:
            log.info("Left non-empty folder in place: %s", PHONE)

    log.info("Unmounted %s", path)


async def toggle(device_id: str) -> None:
    bus = await MessageBus().connect()
    try:
        body = await call(bus, device_id, "isMounted")
        if not body or not isinstance(body[0], bool):
            raise RuntimeError(f"Unexpected isMounted response: {body!r}")

        if body[0]:
            await unmount(bus, device_id)
        else:
            if PHONE.is_symlink():
                raise RuntimeError(f"{PHONE} must not be a symlink.")

            if PHONE.is_dir():
                entries = list(PHONE.iterdir())
                if entries and all(item.is_symlink() for item in entries):
                    for item in entries:
                        item.unlink()
                elif entries:
                    raise RuntimeError(f"{PHONE} exists and isn't empty.")

            await mount(bus, device_id)
    finally:
        bus.disconnect()


def main() -> None:
    try:
        asyncio.run(toggle(select_device()))
    except (OSError, RuntimeError, subprocess.CalledProcessError):
        log.exception("Phone mount toggle failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
