#!/usr/bin/env bash

DIR="$HOME/.cache/keyboard_waybar"
PID="$DIR/wvkbd.pid"

mkdir -p "$DIR"

if [[ -f "$PID" ]]; then
  read -r pid <"$PID"
else
  pid=""
fi

if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
  /usr/sbin/wvkbd-mobintl \
    -L 260 \
    --fn "Liberation Sans 22" \
    --bg 101013 \
    --text F4F5F6 \
    --fg 191a1f \
    --fg-sp 1b1c21 \
    --press 0077ff \
    --press-sp 0077ff \
    --text-sp 33ccff \
    --alpha 210 \
    --bg-alpha 180 \
    --wayland-layer overlay \
    --landscape-layers landscape,cyrillic,landscapespecial \
    &
  echo "$!" >"$PID"
  exit 0
fi

kill -s RTMIN "$pid"
