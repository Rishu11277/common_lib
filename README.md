# BioGlow robots and Smart Drain

## SPIKE Prime robots

Run [library_exporter.py](bioglow/robots/library_exporter.py) once on the hub to install the shared movement library. Then run the mission program for the [left home base](bioglow/robots/missions_left.py) or [right home base](bioglow/robots/missions_right.py). Use the hub arrows to select a mission and the Bluetooth button to start it.

The [robot manifest](bioglow/robots/manifest.md) lists mission letters, motor and sensor ports, and movement commands. When you change the library, follow the [manual copy-and-paste instructions](bioglow/robots/manifest.md#construction) to update the exporter.

## Smart Drain innovation project

The [Smart Drain sketch](bioglow/innovation/production/innovation.py) reads water sensors and controls the drainage route. The macOS display shows live readings and the selected route.

After setup, connect the Arduino UNO R4 WiFi and run these commands from the repository root to build, upload, and open the display.

```sh
cd bioglow/innovation/production
swift run-innovation.swift
```

See the [run guide](bioglow/innovation/production/RUN_COMMANDS.md) for setup and demo mode, and the [converter manifest](bioglow/innovation/production/manifest.md) for supported Python syntax.
