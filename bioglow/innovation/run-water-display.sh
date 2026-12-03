#!/bin/bash
set -euo pipefail

if [[ "$(uname -s)" != Darwin ]]; then
  echo "Water Display requires macOS." >&2
  exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Install Apple's Command Line Tools with xcode-select --install, then retry." >&2
  exit 1
fi

display_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
display_cache="$(mktemp -d)"
trap 'rm -rf -- "$display_cache"' EXIT
swift -module-cache-path "$display_cache" "$display_dir/water_display.swift" "$@"
