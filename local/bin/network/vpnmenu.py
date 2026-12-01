#!/usr/bin/env python3

import logging
import subprocess
import sys
import time
from pathlib import Path

import psutil

FUZZEL_CONFIG = Path.home() / ".config" / "fuzzel" / "waybar.ini"
CONF_DIR = Path(__file__).resolve().parent / "conf"
VPN_LIST = Path("/var/cache/mysysinfo/vpn.list")
WIFI_SERVICES = {
    "iwd.service": "NetworkManager.service",
    "NetworkManager.service": "iwd.service",
}


#########################
# LOGGING
#########################
class ColorFormatter(logging.Formatter):
    def __init__(self) -> None:
        super().__init__()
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


def get_logger(name: str = "NetworkManager") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        h = logging.StreamHandler(sys.stderr)
        h.setFormatter(ColorFormatter())
        logger.addHandler(h)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


log = get_logger()


#########################
# ALL-IN-ONE MANAGER
#########################
class NetworkManager:
    def __init__(self, fuzzel_config, conf_dir, vpn_list, wifi_services):
        self.fuzzel_config = fuzzel_config
        self.conf_dir = conf_dir
        self.vpn_list = vpn_list
        self.wifi_services = wifi_services

    def _run(
        self, cmd: list[str], sudo: bool, input: str | None = None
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

    # --- VPN ---
    def set_network(self, ipv4: bool) -> None:
        val = "1" if ipv4 else "0"
        for iface in ["all", "default", "lo"]:
            self._run(
                ["sysctl", f"net.ipv6.conf.{iface}.disable_ipv6={val}"],
                sudo=True,
            )
        self._run(
            [
                "cp",
                str(self.conf_dir / f"resolvconf{'4' if ipv4 else '6'}.conf"),
                "/etc/resolvconf.conf",
            ],
            sudo=True,
        )
        self._run(
            [
                "cp",
                str(self.conf_dir / f"hosts{'4' if ipv4 else '6'}"),
                "/etc/hosts",
            ],
            sudo=True,
        )
        self._run(
            [
                "cp",
                str(self.conf_dir / f"named{'4' if ipv4 else '6'}.conf"),
                "/etc/named.conf",
            ],
            sudo=True,
        )
        time.sleep(0.5)
        self._run(["resolvconf", "-u"], sudo=True)
        self._run(["systemctl", "restart", "named"], sudo=True)

    def connect_vpn(self, choice: str) -> None:
        if status := self._run(["wg", "show"], True).stdout:
            current_vpn = status.splitlines()[0].split(":", 1)[1].strip()
            self._run(
                [
                    "wg-quick",
                    "down",
                    current_vpn,
                ],
                sudo=False,
            )
        self.set_network(ipv4=False)
        if choice != "Disconnect":
            time.sleep(0.5)
            ipv4 = True
            if self._run(["wg-quick", "up", choice], sudo=False).returncode != 0:
                ipv4 = False
            self.set_network(ipv4=ipv4)

    def menu(self) -> None:
        options = ["Wi-Fi Manager", "VPN Menu", "Change Wi-Fi Backend", "Cancel"]
        choice = self.fuzzel_menu(options)
        if choice == "Wi-Fi Manager":
            procs_dict = {p.name() for p in psutil.process_iter(attrs=["name"])}
            if "NetworkManager" in procs_dict:
                self._run(["kitty", "nmtui"], False)
            elif "iwd" in procs_dict:
                self._run(["kitty", "impala"], False)
            else:
                log.warning("No Wi-Fi backend running")
        elif choice == "VPN Menu":
            vpn_name = sys.argv[1] if len(sys.argv) > 1 else None
            if not vpn_name:
                vpn_lines = self.vpn_list.read_text().splitlines()
                lines = vpn_lines + ["───────────", "Disconnect", "Cancel"]
                vpn_name = self.fuzzel_menu(lines)
            if vpn_name and vpn_name != "Cancel":
                self.connect_vpn(vpn_name)
        elif choice == "Change Wi-Fi Backend":
            self.reset_wifi()
        elif choice in ("Cancel", ""):
            sys.exit(0)


if __name__ == "__main__":
    NetworkManager(
        FUZZEL_CONFIG,
        CONF_DIR,
        VPN_LIST,
        WIFI_SERVICES,
    ).menu()
