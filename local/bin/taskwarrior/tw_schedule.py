#!/usr/bin/env python3

import calendar
import json
import logging
import sqlite3
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

HOME = Path.home()
DB_PATH = HOME / ".local" / "share" / "task" / "taskchampion.sqlite3"
YAML_PATH = HOME / ".local" / "bin" / "taskwarrior" / "dates.yaml"
CONTACTS_PATH = HOME / "Desktop" / "Contacts"
BDAY_GROUPS = ["family", "friends"]
CALENDAR_NAME = "private"
DEFAULT_DUE_IN = 5

log = logging.getLogger("TW-Sync")
logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")


@dataclass(frozen=True)
class Event:
    title: str
    target: date
    schedule: date

    @property
    def key(self) -> tuple[str, str]:
        return self.title, self.target.isoformat()


class EventLoader:
    def __init__(
        self,
        today: date,
        yaml_path: Path,
        contacts_path: Path,
        default_due_days: int,
        bday_groups: list[str],
    ):
        self.today = today
        self.yaml_path = yaml_path
        self.contacts_path = contacts_path
        self.default_due_days = default_due_days
        self.bday_groups = bday_groups

    def load(self) -> list[Event]:
        return self._load_yaml() + self._load_bdays()

    def _load_yaml(self) -> list[Event]:
        events = []
        if data := yaml.safe_load(self.yaml_path.read_text()):
            for item in data.get("weekly", []):
                if isinstance(item, dict) and item.get("name") and item.get("date"):
                    weekdays = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
                    day_of_week = str(item["date"])[:3].title()
                    if day_of_week not in weekdays:
                        log.warning("Invalid weekday: %r", item["date"])
                        continue

                    offset = (weekdays.index(day_of_week) - self.today.weekday()) % 7
                    target = self.today + timedelta(days=offset)
                    events.append(self._yaml_event(item, target))

            for item in data.get("monthly", []):
                if isinstance(item, dict) and item.get("name") and item.get("date"):
                    try:
                        day = int(item["date"])
                        if not 1 <= day <= 31:
                            raise ValueError
                    except (TypeError, ValueError):
                        log.warning("Invalid monthly day: %r", item.get("date"))
                        continue

                    year = self.today.year
                    month = self.today.month
                    day = min(day, calendar.monthrange(year, month)[1])
                    target = date(year, month, day)

                    if target < self.today:
                        if month == 12:
                            year, month = year + 1, 1
                        else:
                            month += 1
                        day = min(day, calendar.monthrange(year, month)[1])
                        target = date(year, month, day)

                    events.append(self._yaml_event(item, target))

            for item in data.get("yearly", []):
                if isinstance(item, dict) and item.get("name") and item.get("date"):
                    raw = item["date"].strip()
                    if len(raw.split("-")) == 2:
                        month, day = map(int, raw.split("-"))
                        target = date(self.today.year, month, day)
                        if target < self.today:
                            target = date(self.today.year + 1, month, day)
                    events.append(self._yaml_event(item, target))

        return events

    def _yaml_event(self, item: dict[str, Any], target: date) -> Event:
        days_before = item.get("due_in")
        if days_before is None:
            days_before = self.default_due_days

        return Event(
            title=item["name"],
            target=target,
            schedule=target - timedelta(days=int(days_before)),
        )

    def _load_bdays(self) -> list[Event]:
        events = []
        for group in self.bday_groups:
            for path in (self.contacts_path / group).glob("*.vcf"):
                try:
                    name = ""
                    bday = ""
                    for line in path.read_text(encoding="utf-8").splitlines():
                        if line.startswith("FN:"):
                            name = line.split(":", 1)[1].strip()
                        elif line.startswith("BDAY:"):
                            bday = line.split(":", 1)[1].strip()

                    if not name or not bday:
                        continue

                    digits = "".join(char for char in bday if char.isdigit())
                    if len(digits) == 8:
                        month, day = int(digits[4:6]), int(digits[6:8])
                    elif len(digits) == 6:
                        month, day = int(digits[2:4]), int(digits[4:6])
                    elif len(digits) == 4:
                        month, day = int(digits[:2]), int(digits[2:])
                    else:
                        continue

                    target = date(self.today.year, month, day)
                    if (month, day) == (2, 29):
                        target = date(self.today.year, 3, 1)

                    if target < self.today:
                        target = date(self.today.year + 1, month, day)
                    schedule = target - timedelta(days=self.default_due_days)
                    events.append(
                        Event(
                            title=f"{name}'s Birthday",
                            target=target,
                            schedule=schedule,
                        )
                    )
                except (OSError, ValueError) as exc:
                    log.warning("Could not parse %s: %s", path.name, exc)
        return events


class EventSync:
    def __init__(
        self,
        today: date,
        db_path: Path,
        calendar_name: str,
    ):
        self.today = today
        self.db_path = db_path
        self.calendar_name = calendar_name

    @staticmethod
    def _run(command: list[str], *, capture: bool = False) -> str:
        try:
            result = subprocess.run(
                command,
                check=True,
                text=True,
                capture_output=capture,
            )
            return result.stdout if capture else ""
        except (OSError, subprocess.CalledProcessError) as exc:
            log.error("Command failed (%s): %s", command[0], exc)
            return ""

    def task_entries(self) -> list[tuple[str, str]]:
        entries_with_due = []
        try:
            with sqlite3.connect(self.db_path) as db:
                if rows := db.execute("SELECT data FROM tasks").fetchall():
                    for (blob,) in rows:
                        try:
                            task = json.loads(blob)
                        except (json.JSONDecodeError, TypeError):
                            continue
                        title = task.get("description").strip()
                        if value := task.get("due"):
                            due = datetime.fromtimestamp(int(value)).date().isoformat()
                            entries_with_due.append((title, due))
        except sqlite3.Error as exc:
            log.error("Could not read Taskwarrior database: %s", exc)

        return entries_with_due

    def khal_entries(self) -> list[tuple[str, str]]:
        khal_events = []
        if output := self._run(
            [
                "khal",
                "list",
                "-a",
                self.calendar_name,
                "--format",
                "{title}|{start-date}",
                self.today.isoformat(),
                (self.today + timedelta(days=365)).isoformat(),
            ],
            capture=True,
        ).splitlines():
            for line in output:
                if "|" in line:
                    for title, event_date in [line.split("|", 1)]:
                        khal_events.append((title.strip(), event_date.strip()))
        return khal_events

    def sync(self, events: list[Event]) -> None:
        tasks = self.task_entries()
        khalendar = self.khal_entries()
        for event in events:
            if event.key not in khalendar:
                log.info("Khal: Adding: %s on %s", *event.key)
                self._run(
                    [
                        "khal",
                        "new",
                        event.key[1],
                        event.title,
                    ]
                )
            else:
                log.info("Skipping: Khal: Present: %s on %s", *event.key)

            if event.key in tasks:
                log.info("Skipping: TW: Present: %s on %s", event.title, event.key[1])
                continue

            if self.today < event.schedule:
                log.info("Skipping: TW: %s Until: %s", event.title, event.schedule)
                continue

            log.info("TW: Adding: %s due %s", *event.key)
            self._run(
                [
                    "task",
                    "add",
                    event.title,
                    f"due:{event.key[1]}",
                ]
            )


if __name__ == "__main__":
    today = date.today()
    events = EventLoader(
        today,
        YAML_PATH,
        CONTACTS_PATH,
        DEFAULT_DUE_IN,
        BDAY_GROUPS,
    ).load()
    EventSync(today, DB_PATH, CALENDAR_NAME).sync(events)
