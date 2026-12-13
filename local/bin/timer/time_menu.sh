#!/usr/bin/env bash

CHOICE_1="Calendar"
CHOICE_2="Set Timer"
CHOICE_3="Change Timezone"

MENU="$CHOICE_1
$CHOICE_2
$CHOICE_3
Cancel"

LINES=$(echo "$MENU" | wc -l)
CHOICE=$(printf "%s\n" "$MENU" | fuzzel --dmenu --hide-prompt --lines "$LINES" --config="$HOME/.config/fuzzel/waybar.ini" --anchor="top-left")

case "$CHOICE" in
"$CHOICE_1")
  exec kitty ikhal
  ;;
"$CHOICE_2")
  "$HOME/.local/bin/timer/topwatch.py" --start
  ;;
"$CHOICE_3")
  current_tz=$(timedatectl show --property=Timezone --value)
  TZONE=$(timedatectl list-timezones | sort -u |
    fuzzel --dmenu --prompt="Timezone ($current_tz): ")
  if [ -n "$TZONE" ]; then
    timedatectl set-timezone "$TZONE"
    pkill -RTMIN+4 waybar
  fi
  ;;
"Cancel" | "")
  exit 0
  ;;
esac
