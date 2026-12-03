# Runoff Relay commands for macOS

Install Arduino IDE in /Applications, plug in one Arduino UNO R4 WiFi, and close Arduino IDE and Serial Monitor. If macOS prompts for Apple Command Line Tools, finish installing them and retry.

## With turbidity

```bash
r="$HOME/Developer/common_lib"; (test -d "$r/.git" || git clone https://github.com/rishu11277/common_lib.git "$r") && git -C "$r" pull --ff-only && bash "$r/bioglow/innovation/run-innovation.sh" innovation_turbidity.cpp
```

## Without turbidity

```bash
r="$HOME/Developer/common_lib"; (test -d "$r/.git" || git clone https://github.com/rishu11277/common_lib.git "$r") && git -C "$r" pull --ff-only && bash "$r/bioglow/innovation/run-innovation.sh" innovation_noturbidity.cpp
```

Each command clones the repo if needed, pulls updates, installs missing Arduino dependencies, compiles and uploads the selected sketch, then opens the live display. Press Esc to close the display.
