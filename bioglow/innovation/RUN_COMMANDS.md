# Runoff Relay commands for macOS

Install Arduino IDE in /Applications, plug in one Arduino UNO R4 WiFi, and close Arduino IDE and Serial Monitor. If macOS prompts for Apple Command Line Tools, finish installing them and retry.

If the Arduino is unplugged, either command opens the display at **CONNECTION LOST** without compiling or uploading. Plugging in a board can restore live readings if it already runs the matching sketch; otherwise, close the display and rerun the command to upload it.

## One command, either mode

```bash
r="$HOME/Developer/common_lib"; (test -d "$r/.git" || git clone https://github.com/rishu11277/common_lib.git "$r") && git -C "$r" pull --ff-only && bash "$r/bioglow/innovation/run-innovation.sh"
```

With the updated firmware uploaded, use **Use turbidity** beside the audio button to switch routing modes live. It starts enabled. If the Arduino is unplugged, the selection is sent when it reconnects. An older sketch must be updated before it can confirm the mode.

## With turbidity

```bash
r="$HOME/Developer/common_lib"; (test -d "$r/.git" || git clone https://github.com/rishu11277/common_lib.git "$r") && git -C "$r" pull --ff-only && bash "$r/bioglow/innovation/run-innovation.sh" innovation_turbidity.cpp
```

## Without turbidity

```bash
r="$HOME/Developer/common_lib"; (test -d "$r/.git" || git clone https://github.com/rishu11277/common_lib.git "$r") && git -C "$r" pull --ff-only && bash "$r/bioglow/innovation/run-innovation.sh" innovation_noturbidity.cpp
```

Each command clones the repo if needed, pulls updates, installs missing Arduino dependencies, compiles and uploads the selected sketch, then opens the live display. Press Esc to close the display.

## What each file does

| File | Purpose |
| --- | --- |
| `innovation_turbidity.cpp` | Live routing with measured turbidity and TDS. |
| `innovation_noturbidity.cpp` | Routes without measured turbidity; retains the firmware's 5 NTU substitute and hides turbidity on the display. |
| `innovation_core.h` | Shared firmware: 128 blocks of 64 samples per filtered measurement. |
| `turbidity_calibration.cpp` | Standalone voltage calibration. Uses A0; live firmware uses A3. |
| `relay_test.cpp` | Standalone relay test on D9 and D10. |
| `run-innovation.sh` | Builds and uploads the selected firmware, then opens the display. |
| `run-water-display.sh`, `water_display.swift` | macOS display launcher and application. |

The calibration and relay tests are separate sketches; don't upload them for a live run. To build without uploading, pass `--verify` after the sketch filename. To preview the display without a board, run `bash run-water-display.sh --demo` from this folder.
