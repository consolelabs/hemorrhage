#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
top="$PWD"
blood="${BLOOD:-$HOME/.blood/bin/blood}"
mkdir -p .build/src
rsync -a --delete --exclude '.*' src/ .build/src/
cp package.blood package.lock .build/
cd .build
if [ "${1:-}" = test ]; then exec "$blood" test; fi
"$blood" build hemorrhage.main -o hemorrhage
mv hemorrhage "$top/${1:-hemorrhage}"
