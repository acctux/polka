#!/usr/bin/env bash

icon=''
mount_dir="$HOME/Phone/Internal shared storage"

if kdeconnect-cli --list-available 2>/dev/null | grep -qi 'paired and reachable'; then
  if [[ -L "$mount_dir" && -d "$mount_dir" ]]; then
    printf '{"text":"%s","tooltip":"Phone mounted\\t\\n\\nLeft: Unmount Phone\\t\\nMiddle: Scrcpy\\t\\nRight: SMS\\t","class":"mounted"}\n' "$icon"
  else
    printf '{"text":"%s","tooltip":"Phone connected\\t\\n\\nLeft: Mount Phone\\t\\nMiddle: Scrcpy\\t\\nRight: SMS\\t","class":"connected"}\n' "$icon"
  fi
else
  printf '{"text":""}\n'
fi
