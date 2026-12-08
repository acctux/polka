#!/usr/bin/env python3

import json
import logging
import subprocess
import sys
import time
from pathlib import Path

import psutil

FUZZEL_CONFIG = Path.home() / ".config" / "fuzzel" / "waybar.ini"
VPN_LIST = Path("/var/cache/mysysinfo/vpn.list")
WIFI_SERVICES = {
    "iwd.service": "NetworkManager.service",
    "NetworkManager.service": "iwd.service",
}
WAYBAR_SIGNAL = 11


#########################
# LOGGING
#########################
class ColorFormatter(logging.Formatter):
    def __init__(self) -> None:
        self.colors = {
            logging.INFO: "\033[36m",
            logging.WARNING: "\033[93m",
            logging.ERROR: "\033[31m",
        }
        self.reset = "\033[0m"
        self.name_color = "\033[93m"

    def format(self, record: logging.LogRecord) -> str:
        name = f"{self.name_color}{record.name}{self.reset}"
        color = self.colors.get(record.levelno, "")
        msg = f"{color}{record.getMessage()}{self.reset}"
        return f"{name}: {msg}"


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        h = logging.StreamHandler(sys.stderr)
        h.setFormatter(ColorFormatter())
        logger.addHandler(h)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


log = get_logger("NetworkManager")


#########################
# ALL-IN-ONE MANAGER
#########################
class NetworkManager:
    def __init__(
        self,
        fuzzel_config: Path,
        vpn_list: Path,
        wifi_services: dict[str, str],
        way_signal: int,
    ):
        self.fuzzel_config = fuzzel_config
        self.vpn_list = vpn_list
        self.wifi_services = wifi_services
        self.way_signal = way_signal

    def _run(
        self,
        cmd: list[str],
        sudo: bool,
        input: str | None = None,
    ) -> subprocess.CompletedProcess:
        if sudo:
            cmd = ["sudo", "-A"] + cmd
        log.info(f"Running {cmd}")
        return subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            input=input,
            check=False,
        )

    def fuzzel_menu(self, options: list[str]) -> str:
        menu_text = "\n".join(options)
        width = max(map(len, options))
        lines = str(len(options))
        cmd = [
            "fuzzel",
            "--dmenu",
            f"--width={width}",
            "--x-margin=60",
            "--lines",
            lines,
            "--config",
            str(self.fuzzel_config),
        ]
        return self._run(cmd, False, input=menu_text).stdout.strip()

    def reset_wifi(self) -> None:
        for current, target in self.wifi_services.items():
            cmd = ["systemctl", "is-active", current]
            if self._run(cmd, False).stdout.strip() != "active":
                continue
            cmd = [
                "zenity",
                "--question",
                "--text",
                f"{current} running. Switch to {target}?",
            ]
            if self._run(cmd, False).returncode != 0:
                log.info("Wi-Fi reset aborted by user.")
                return
            log.info(f"Switching from {current} to {target}...")
            self._run(["systemctl", "stop", current], True)
            self._run(["modprobe", "-r", "rtw89_8852be"], True)
            time.sleep(1)
            self._run(["modprobe", "rtw89_8852be"], True)
            time.sleep(10)
            self._run(["systemctl", "start", target], True)
            log.info(f"Switched from {current} to {target} successfully.")
            return
        log.info("Neither iwd nor NetworkManager is active. No changes made.")

    def update_deluge_interfaces(self, interface: str) -> None:
        path = Path.home() / ".config/deluge/core.conf"
        service = ["systemctl", "--user"]
        was_running = (
            self._run(
                service + ["is-active", "--quiet", "deluged.service"],
                sudo=False,
            ).returncode
            == 0
        )
        if was_running:
            self._run(service + ["stop", "deluged.service"], sudo=False)
        try:
            text = path.read_text(encoding="utf-8")
            decoder = json.JSONDecoder()
            _, header_end = decoder.raw_decode(text)
            config, _ = decoder.raw_decode(text, header_end)
            config["listen_interface"] = interface
            config["outgoing_interface"] = interface
            path.write_text(
                text[:header_end] + json.dumps(config, indent=4) + "\n",
                encoding="utf-8",
            )
        finally:
            if was_running:
                self._run(service + ["start", "deluged.service"], sudo=False)

    def connect_vpn(self, choice: str) -> None:
        if status := self._run(["wg", "show"], True).stdout:
            current_vpn = status.splitlines()[0].split(":", 1)[1].strip()
            if current_vpn:
                self._run(["wg-quick", "down", current_vpn], sudo=True)
        if choice != "Disconnect":
            time.sleep(0.5)
            self._run(["wg-quick", "up", choice], sudo=True)
            self.update_deluge_interfaces(choice)
        self.update_waybar()

    def update_waybar(self):
        subprocess.run(
            ["pkill", f"-RTMIN+{self.way_signal}", "waybar"],
            check=False,
        )

    def menu(self) -> None:
        choice = self.fuzzel_menu(
            [
                "Wi-Fi Manager",
                "VPN Menu",
                "Change Wi-Fi Backend",
                "Cancel",
            ]
        )

        if choice == "Wi-Fi Manager":
            running = {
                process.info["name"]
                for process in psutil.process_iter(attrs=["name"])
                if process.info["name"]
            }
            terminal_cmd = ""
            if "NetworkManager" in running:
                terminal_cmd = ["kitty", "nmtui"]
            elif "iwd" in running:
                terminal_cmd = ["kitty", "impala"]
            if terminal_cmd:
                self._run(terminal_cmd, False)
            else:
                log.warning("No Wi-Fi backend running")

        elif choice == "VPN Menu":
            vpn_l = self.vpn_list.read_text().splitlines()
            settings_option = "Set WG Confs"
            cancel_option = "Cancel"
            border = "─" * max(
                map(len, vpn_l + [settings_option, cancel_option, "Disconnect"])
            )

            selection = self.fuzzel_menu(
                vpn_l + [border, "Disconnect", settings_option, cancel_option]
            )

            if selection in ("", cancel_option, border):
                return
            if selection == settings_option:
                settings_script = Path.home() / ".local/bin/network/wg-settings.py"
                self._run(
                    [
                        "kitty",
                        "--hold",
                        "sudo",
                        "-A",
                        sys.executable,
                        str(settings_script),
                    ],
                    False,
                )
                return

            self.connect_vpn(selection)

        elif choice == "Change Wi-Fi Backend":
            self.reset_wifi()

        elif choice in ("Cancel", ""):
            sys.exit(0)


if __name__ == "__main__":
    NetworkManager(
        FUZZEL_CONFIG,
        VPN_LIST,
        WIFI_SERVICES,
        WAYBAR_SIGNAL,
    ).menu()
