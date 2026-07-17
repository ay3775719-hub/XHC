#!/usr/bin/env sh
set -eu

SOURCE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DESTINATION=${1:-"$HOME/.agents/skills/xhs-topic-organizer-skill"}

mkdir -p "$DESTINATION"
if [ "$SOURCE_DIR" != "$DESTINATION" ]; then
  tar --exclude=.runtime --exclude=.git -cf - -C "$SOURCE_DIR" . | tar -xf - -C "$DESTINATION"
fi
printf 'Installed: %s\n' "$DESTINATION"

if command -v python3 >/dev/null 2>&1; then
  python3 "$DESTINATION/scripts/bootstrap.py" install
elif command -v python >/dev/null 2>&1; then
  python "$DESTINATION/scripts/bootstrap.py" install
else
  printf '%s\n' 'Python 3 is required for the one-time bootstrap.' >&2
  exit 1
fi

printf '%s\n' 'Open a new task and invoke: /xhs-topic-organizer-skill <material folders> 按我们流程走'
