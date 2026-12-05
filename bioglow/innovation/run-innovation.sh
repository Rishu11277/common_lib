#!/bin/bash
set -euo pipefail

# Accept only the two live firmware entry points.
case "${1:-innovation_turbidity.cpp}" in
  innovation_turbidity.cpp|innovation_noturbidity.cpp) source_name="${1:-innovation_turbidity.cpp}" ;;
  *) echo "Usage: bash run-innovation.sh {innovation_turbidity.cpp|innovation_noturbidity.cpp} [--verify]" >&2; exit 2 ;;
esac
if [[ $# -gt 2 || ( $# -eq 2 && "$2" != --verify ) ]]; then
  echo "Only --verify is supported as a second argument." >&2
  exit 2
fi

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
open_display() {
  if [[ "$source_name" == innovation_noturbidity.cpp ]]; then
    bash "$project_dir/run-water-display.sh" --no-turbidity
  else
    bash "$project_dir/run-water-display.sh"
  fi
}

if [[ "${2:-}" != --verify ]]; then
  shopt -s nullglob
  ports=(/dev/cu.usbmodem*)
  case ${#ports[@]} in
    0)
      echo "No Arduino detected. Opening the display without uploading."
      open_display
      exit 0
      ;;
    1) ;;
    *) echo "Connect exactly one Arduino UNO R4 WiFi over USB, then retry." >&2; exit 1 ;;
  esac
fi

# Prefer Arduino CLI on PATH; fall back to the IDE bundle.
cli="$(command -v arduino-cli || true)"
if [[ -z "$cli" ]]; then
  cli='/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'
fi
if [[ ! -x "$cli" ]]; then
  echo "Arduino CLI not found. Install Arduino IDE in /Applications or put arduino-cli on PATH." >&2
  exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Install Apple's Command Line Tools with xcode-select --install, then retry." >&2
  exit 1
fi
# Stage one sketch and its shared header in an isolated build folder.
work_dir="$(mktemp -d)"
trap 'rm -rf -- "$work_dir"' EXIT
sketch="$work_dir/${source_name%.cpp}"
mkdir "$sketch"
touch "$sketch/${source_name%.cpp}.ino"
cp "$project_dir/$source_name" "$project_dir/innovation_core.h" "$sketch/"
fqbn=arduino:renesas_uno:unor4wifi
# Check local dependencies before updating indexes or downloading.
installed_cores="$("$cli" core list || true)"
installed_libs="$("$cli" lib list || true)"
missing_libs=()
for lib in OneWire DallasTemperature; do
  if ! grep -Eq "^${lib}[[:space:]]" <<< "$installed_libs"; then
    missing_libs+=("$lib")
  fi
done
if ! grep -Eq '^arduino:renesas_uno[[:space:]]' <<< "$installed_cores"; then
  echo "Installing Arduino UNO R4 board support..."
  "$cli" core update-index
  "$cli" core install arduino:renesas_uno
fi
if (( ${#missing_libs[@]} )); then
  echo "Installing Arduino sensor libraries..."
  "$cli" lib update-index
  "$cli" lib install "${missing_libs[@]}"
fi
# GravityTDS is installed from its upstream repository.
if ! grep -Eq '^GravityTDS[[:space:]]' <<< "$installed_libs"; then
  echo "Installing DFRobot GravityTDS..."
  sketchbook="$("$cli" config get directories.user)"
  mkdir -p "$sketchbook/libraries"
  if [[ ! -f "$sketchbook/libraries/GravityTDS/GravityTDS.h" ]]; then
    git clone --depth 1 https://github.com/DFRobot/GravityTDS.git "$sketchbook/libraries/GravityTDS"
  fi
fi
# Compile once; reuse the output for upload.
echo "Compiling ${source_name}..."
"$cli" compile --fqbn "$fqbn" --build-path "$work_dir/build" "$sketch"
if [[ "${2:-}" == --verify ]]; then exit 0; fi

echo "Uploading $source_name to ${ports[0]}…"
"$cli" upload --fqbn "$fqbn" --port "${ports[0]}" --input-dir "$work_dir/build" "$sketch"
echo "Opening live Water Display..."
# Let the display rediscover the board if its USB port changes after upload.
open_display
