#!/bin/sh
MUSIC_DIR="$HOME/Desktop/Music"

mpc clear || exit 1

for file; do
  case "$file" in
  "$MUSIC_DIR"/*) rel=${file#"$MUSIC_DIR"/} ;;
  *)
    echo "File is outside MPD music_directory: $MUSIC_DIR: $file"
    exit 1
    ;;
  esac

  mpc add "$rel" || exit 1
done

mpc play
