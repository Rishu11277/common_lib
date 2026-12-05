#!/bin/bash
set -euo pipefail

# Check macOS and the Swift toolchain before building.
if [[ "$(uname -s)" != Darwin ]]; then
  echo "Water Display requires macOS." >&2
  exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Install Apple's Command Line Tools with xcode-select --install, then retry." >&2
  exit 1
fi

display_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
display_cache="${RUNOFF_DISPLAY_CACHE:-$HOME/Library/Caches/org.runoffrelay.water-display}"
umask 077
mkdir -p "$display_cache/modules"
display_source="$display_dir/water_display.swift"
# Invalidate the cached binary when the source or toolchain context changes.
display_key="$( { shasum -a 256 < "$display_source"; uname -m; sw_vers -buildVersion; xcode-select -p; } | shasum -a 256 )"
display_binary="$display_cache/water-display-${display_key%% *}"
if [[ ! -x "$display_binary" ]]; then
  echo "Building Water Display (first launch only for this version)…"
  # Build in a temporary folder before replacing the cached executable.
  display_build="$(mktemp -d "$display_cache/build.XXXXXXXX")"
  trap 'rm -rf -- "$display_build"' EXIT
  swiftc -module-cache-path "$display_cache/modules" "$display_source" -o "$display_build/water-display"
  mv -f "$display_build/water-display" "$display_binary"
  rmdir "$display_build"
  trap - EXIT
fi
# Forward demo, test, and serial arguments to the display.
export RUNOFF_STARTUP_AUDIO="$display_dir/purple-rain.mp3"
exec "$display_binary" "$@"
