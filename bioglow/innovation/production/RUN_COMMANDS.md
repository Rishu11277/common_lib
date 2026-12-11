# Smart Drain on macOS

## Set up and launch with one command

With Git, Swift, Python 3.10 or newer (`python3`), and Arduino IDE 2 in `/Applications`, connect one UNO R4 WiFi by USB and close any open Serial Monitor. Paste the whole block into Terminal from any folder. Internet access is required.

```sh
(
  set -e
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  git clone --depth 1 --branch main https://github.com/Rishu11277/common_lib.git "$work/common_lib"
  cd "$work/common_lib/bioglow/innovation/production"

  swift run-innovation.swift
)
```

Each run uses a fresh temporary copy of GitHub’s `main` and leaves existing checkouts untouched. The launcher installs missing board support and sensor libraries, uploads Smart Drain, and opens the display. With the board unplugged, the display opens at **CONNECTION LOST**. Use **Use turbidity** to switch modes and **Esc** to quit.

## Launch options

To change modes, add a flag to the final `swift run-innovation.swift` line.

| Flag | What it does |
| --- | --- |
| `--demo` | Preview without an Arduino |
| `--display-only` | Open live readings without uploading firmware |
| `--verify` | Compile firmware without uploading |
| `--self-test` | Test display telemetry parsing |

In a development checkout, edit `innovation.py` to change the Smart Drain sketch. Run `swift run-innovation.swift --verify` from the production folder to translate and compile it for the UNO R4 WiFi.

For converter syntax and types, see [manifest.md](manifest.md).
