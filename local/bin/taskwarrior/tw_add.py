#!/usr/bin/env python3

import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

FUZZEL_CONFIG = Path.home() / ".config" / "fuzzel" / "waybar.ini"
DATA_FILE = Path(__file__).parent / "dates.yaml"
EVENT_TYPES = ("weekly", "monthly", "yearly")


@dataclass
class Event:
    name: str
    date: str
    due_in: int | None


@dataclass
class TypedEvent:
    type: str
    events: list[Event]


class EventManager:
    def __init__(self, data_file: Path, event_types: tuple[str, ...]):
        self.data_file = data_file
        self.event_types = event_types

    def load(self) -> list[TypedEvent]:
        data = {}
        full_list = []
        if self.data_file.exists():
            data = yaml.safe_load(self.data_file.read_text()) or {}
        for kind in self.event_types:
            kind_events = []
            for item in data.get(kind, []):
                kind_events.append(
                    Event(item["name"], str(item["date"]), item.get("due_in"))
                )
            full_list.append(TypedEvent(type=kind, events=kind_events))
        return full_list

    def save(self, groups: list[TypedEvent]) -> None:
        data = {}
        for group in groups:
            data[group.type] = []
            for event in group.events:
                data[group.type].append(
                    {
                        "name": event.name,
                        "date": event.date,
                        "due_in": event.due_in,
                    }
                )

        self.data_file.write_text(yaml.safe_dump(data, sort_keys=False))


class App:
    def __init__(self, fuzzel_conf: Path, manager: EventManager):
        self.manager = manager
        self.fuzzel_conf = fuzzel_conf

    def zenity_input(self, text: str) -> str:
        result = subprocess.run(
            [
                "zenity",
                "--entry",
                "--title=New Event",
                f"--text={text}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout.strip()

    def run(self) -> None:
        menu_opts = [
            "Create Recurring Event",
            "Delete Recurring Event",
            "Create Task",
            "Cancel",
        ]
        choice = subprocess.run(
            [
                "fuzzel",
                "--dmenu",
                f"--width={max(map(len, menu_opts))}",
                "--config",
                str(self.fuzzel_conf),
                "--lines",
                str(len(menu_opts)),
                "--anchor=top-left",
            ],
            input="\n".join(menu_opts),
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        actions = {
            menu_opts[0]: self.create_event,
            menu_opts[1]: self.delete_event,
            menu_opts[2]: self.create_task,
        }
        if action := actions.get(choice):
            action()

    def create_event(self) -> None:
        name = self.zenity_input("Event name:")
        if not name:
            return
        date = self.zenity_input(
            "Weekday (Sun), monthly date (15), or yearly date (02-14):"
        )
        if not date:
            return

        try:
            due_text = self.zenity_input("Days notice (blank for none):")
            due_in = int(due_text) if due_text else None
        except ValueError:
            print("Days notice must be an integer or blank.")
            return

        if len(date) == 3 and date.isalpha():
            new_event_type = "weekly"
        elif date.isdigit() and 1 <= int(date) <= 31:
            new_event_type = "monthly"
        else:
            new_event_type = "yearly"

        groups = self.manager.load()
        for item in groups:
            if item.type == new_event_type:
                item.events.append(Event(name.strip(), str(date), due_in))
                self.manager.save(groups)
                print(f"created: {name} ({new_event_type})")

    def delete_event(self) -> None:
        groups = self.manager.load()
        events = []
        for group in groups:
            for event in group.events:
                events.append((group, event))

        if not events:
            print("No events found to delete.")
            return

        command = [
            "zenity",
            "--list",
            "--title=Delete Event",
            "--text=Select event to delete",
            "--column=Name",
            "--column=Date",
            "--column=Due/Notice Days",
            "--column=Type",
            "--print-column=1",
            "--height=400",
            "--width=600",
        ]
        for group, event in events:
            command.extend([event.name, event.date, str(event.due_in), group.type])

        if selected := subprocess.run(
            command, capture_output=True, text=True, check=False
        ).stdout.strip():
            for group in groups:
                remaining_events = []
                for event in group.events:
                    if event.name != selected:
                        remaining_events.append(event)
                group.events = remaining_events

            self.manager.save(groups)
            print(f"deleted: {selected}")

    def create_task(self) -> None:
        name = self.zenity_input("Task description:")
        if not name:
            return

        command = ["task", "add", name]
        if due := self.zenity_input(
            "Due: e.g. 2026-11-08, eom, tomorrow, mon, 1st, 3rd (or blank):"
        ):
            command.append(f"due:{due}")
            for task_opt, title in (
                ("scheduled", "Scheduled: e.g. 2026-11-08, due-4d (or blank):"),
                ("wait", "Wait: e.g. 2026-11-08, december, due-7d (or blank):"),
            ):
                if input_val := self.zenity_input(title):
                    command.append(f"{task_opt}:{input_val}")

        try:
            subprocess.run(command, capture_output=True, text=True, check=True)
            subprocess.run(["pkill", "-RTMIN+8", "waybar"], check=False)
            print(f"created task: {name}")
        except FileNotFoundError:
            print("Taskwarrior not installed or not on PATH.")
        except subprocess.CalledProcessError as error:
            print(f"Error adding task: {error.stderr.strip()}")


if __name__ == "__main__":
    manager = EventManager(DATA_FILE, EVENT_TYPES)
    App(FUZZEL_CONFIG, manager).run()
