#!/usr/bin/env sh
set -eu
SOURCE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DESTINATION=${1:-"$HOME/.agents/skills/xhs-topic-organizer-skill"}
mkdir -p "$DESTINATION"
cp -R "$SOURCE_DIR"/. "$DESTINATION"/
printf 'Installed: %s\n' "$DESTINATION"
