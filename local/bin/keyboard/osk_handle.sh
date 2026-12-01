#!/usr/bin/env bash

CACHE="$HOME/.cache/keyboard_waybar/wvkbd_last_signal"
PID="$HOME/.cache/keyboard_waybar/wvkbd.pid"

mkdir -p "$HOME/.cache/keyboard_waybar"

if [[ ! -f "$PID" ]] || ! kill -0 "$(cat "$PID")" 2>/dev/null; then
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
  echo 1 >"$CACHE"
  exit 0
fi

last=$(cat "$CACHE" 2>/dev/null || echo 2)
sig=$((last == 2 ? 1 : 2))

kill -SIGUSR"$sig" "$(cat "$PID")"
echo "$sig" >"$CACHE"
