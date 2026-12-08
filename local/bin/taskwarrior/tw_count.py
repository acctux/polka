#!/usr/bin/env python3

import json
import subprocess


def main():
    result = subprocess.run(
        [
            "task",
            "status:pending",
            "export",
        ],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    data = json.loads(result)
    if not data:
        print(json.dumps({"text": ""}))
        return
    way_class = ""
    task_lines: list[str] = []
    for task in data:
        desc = task.get("description")
        task_lines.append(f"• {desc}\t")
        urgency: float = task.get("urgency")
        if urgency >= 8:
            way_class = "critical"
    sum_tasks = str(len(task_lines))
    tooltip: str = f"Active: {sum_tasks}\t\n" + "\n".join(task_lines)
    output: dict[str, str] = {
        "text": sum_tasks,
        "tooltip": tooltip,
        "class": way_class,
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()
