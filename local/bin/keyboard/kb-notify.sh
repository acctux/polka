#!/usr/bin/env bash

get_lang() {
  local keymap
  keymap=$(hyprctl devices -j | jq -r \
    '.keyboards[] | select(.name == "at-raw-set-2-keyboard") | .active_keymap')

  case "$keymap" in
  "English (US)") echo "English language" ;;
  "Russian") echo "Русский язык" ;;
  "Russian (phonetic)") echo "Русский язык — фонетическая раскладка" ;;
  "Ukrainian") echo "Українська мова" ;;
  *) echo "$keymap" ;;
  esac
}

swayosd-client --custom-icon "input-keyboard" --custom-message "$(get_lang)"
