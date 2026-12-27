#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")/.."
limit="${LIMIT:-600}"
mole="${MOLE:-$(command -v mo || true)}"

timed() {
  local name="$1"
  shift
  /usr/bin/time -p perl -e 'alarm shift; exec @ARGV' "$limit" "$@" </dev/null >/dev/null 2>"$tmp"
  awk -v n="$name" '/^real/{r=$2} /^user/{u=$2} /^sys/{s=$2} END{printf "%-28s %8.2f s   %8.2f s of CPU\n", n, r, u+s}' "$tmp"
}

tmp="$(mktemp)"
trap 'unlink "$tmp"' EXIT
export MO_NO_OPLOG=1 NO_COLOR=1

for _ in 1 2 3; do
  timed "hemorrhage clean" ./hemorrhage clean --dry-run
  timed "hemorrhage purge" ./hemorrhage purge --dry-run
done
if [ -n "$mole" ]; then
  timed "mo clean --dry-run" "$mole" clean --dry-run
  timed "mo purge --dry-run" "$mole" purge --dry-run
else
  echo "Mole isn't installed, so there's nothing to compare with."
fi
echo "Anything that reached $limit s was stopped there. Both tools only list here; nothing is deleted."
