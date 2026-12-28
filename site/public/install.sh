#!/bin/sh
set -eu

repo="https://github.com/consolelabs/hemorrhage"
file="hemorrhage-macos-arm64.tar.gz"
dir="${HEMORRHAGE_DIR:-$HOME/.local/bin}"
tmp=""

stop() {
  printf '%s\n' "$1" >&2
  exit 1
}

others() {
  mine="$(realpath "$dir/hemorrhage")"
  seen=":$mine:"
  brewed=""
  set -f
  IFS=:
  for d in $PATH "$HOME/.local/bin" /usr/local/bin /opt/homebrew/bin /usr/local/opt/hemorrhage/bin /opt/homebrew/opt/hemorrhage/bin; do
    [ -x "$d/hemorrhage" ] || continue
    real="$(realpath "$d/hemorrhage")"
    case "$seen" in *":$real:"*) continue ;; esac
    seen="$seen$real:"
    LC_ALL=C grep -aq "hemorrhage: see what your Mac can lose" "$real" || continue
    version="$("$real" --version 2>/dev/null || true)"
    printf 'another copy is at %s%s.\n' "$d/hemorrhage" "${version:+, version ${version#hemorrhage }}"
    case "$real" in */Cellar/hemorrhage/*) brewed=1 ;; esac
  done
  unset IFS
  set +f
  [ "$seen" != ":$mine:" ] || return 0
  first="$(command -v hemorrhage || true)"
  if [ -n "$first" ] && [ "$(realpath "$first")" != "$mine" ]; then
    printf '%s comes first on your path, so that is the one that starts.\n' "$first"
  fi
  [ -z "$brewed" ] || printf 'to remove the Homebrew copy: brew uninstall hemorrhage\n'
}

main() {
  [ "$(uname -s)" = Darwin ] || stop "hemorrhage only runs on macOS."
  [ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ] || stop "hemorrhage needs a Mac with Apple silicon."
  [ "$(sw_vers -productVersion | cut -d . -f 1)" -ge 15 ] || stop "hemorrhage needs macOS 15 or newer."

  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT

  for part in "$file" "$file.sha256"; do
    curl -fsSL "$repo/releases/latest/download/$part" -o "$tmp/$part" || stop "couldn't download $part from $repo. nothing was installed."
  done
  (cd "$tmp" && shasum -a 256 -c "$file.sha256" >/dev/null 2>&1) || stop "the download doesn't match its checksum. nothing was installed."

  tar xzf "$tmp/$file" -C "$tmp"
  mkdir -p "$dir"
  mv -f "$tmp/hemorrhage" "$dir/hemorrhage"
  short=""
  if [ ! -e "$dir/hem" ] || [ "$(readlink "$dir/hem")" = hemorrhage ]; then
    ln -sf hemorrhage "$dir/hem"
    short=", or hem for short"
  fi
  printf 'installed %s in %s\n' "$("$dir/hemorrhage" --version)" "$dir"

  case ":$PATH:" in
    *":$dir:"*) printf 'start it with: hemorrhage%s\n' "$short" ;;
    *) printf 'that folder is not on your path yet. add this line to ~/.zshrc, then open a new terminal:\n  export PATH="%s:$PATH"\nstart it with: hemorrhage%s\n' "$dir" "$short" ;;
  esac
  others
}

main
