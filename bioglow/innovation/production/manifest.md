# Python-to-Arduino converter

[`python_to_arduino.py`](python_to_arduino.py) translates the Smart Drain sketch in [`innovation.py`](innovation.py) into native Arduino C++. It requires Python 3.10 or newer. The Swift launcher generates the C++ in a temporary build folder and compiles it for the UNO R4 WiFi. See [RUN_COMMANDS.md](RUN_COMMANDS.md) for setup, builds, and launch options.

## Supported Python

| Feature | Supported form |
| --- | --- |
| Variables | Annotate declarations and initialize them. Put module-level variables before functions. |
| Constants | `NAME: Final[int] = 128` emits a C++ `constexpr`. Import `Final` from `typing`. |
| Functions | Annotate every argument and the return type. Function docstrings are allowed. Use plain positional parameters. `-> None` emits `void`. |
| Control flow | `if`, `else`, `while`, `for pin in pins` over a named fixed array, `range(stop)`, `range(start, stop)`, `range(start, stop, step)`, `break`, `continue`, and `return`. |
| Expressions | Arithmetic (`+`, `-`, `*`, `/`), bitwise operations (`&`, `\|`, `^`, `~`, `<<`, `>>`), single comparisons, Boolean expressions, conditional expressions, indexing, and positional calls. |

`range` excludes the stop value. Its optional step must be a nonzero integer literal. For example, `range(5, 0, -2)` visits 5, 3, and 1. Arithmetic and binary bitwise operators also support compound assignment, such as `total += sample` and `flags |= mask`.

## Types

| Python annotation | Generated C++ |
| --- | --- |
| `int`, `float`, `bool` | `int`, `float`, `bool` |
| `str` | `const char*`, for C-string output |
| `ULong` | `unsigned long`, used for Arduino timing |
| `double` | `double` |
| `Int8`, `Int16`, `Int32` | `int8_t`, `int16_t`, `int32_t` |
| `UInt8`, `UInt16`, `UInt32` | `uint8_t`, `uint16_t`, `uint32_t` |
| `Sample` | Pointer to a function that takes no arguments and returns `float` |
| `FloatArray[N]`, `IntArray[N]`, `BoolArray[N]` | Fixed arrays of `float`, `int`, or `bool` |
| `ByteArray[N]`, `ULongArray[N]` | Fixed arrays of `uint8_t` or `unsigned long` |

Use `samples: FloatArray[N] = [0.0] * N` to zero-initialize a buffer. For explicit values, use a literal size matching the list length, as in `pins: ByteArray[2] = [9, 10]`.

Numeric expressions follow C++ rules. Use a floating-point operand for fractional division. Use Boolean operands for `and` and `or`. Keep declarations inside the blocks where they are used and use `global` when reassigning module-level state from a function.

## Arduino integration

Use named imports from `arduino` for pins, `Serial`, and board functions. The converter resolves those names through the C++ build. Importing any built-in sensor helper adds the DallasTemperature, GravityTDS, and OneWire adapters to the output. For a custom hardware adapter, the converter accepts a header path through `--bridge`.

The converter reports unsupported syntax with the Python line and column. Generated `#line` directives help Arduino compiler errors point back to the sketch. Use the build check in [RUN_COMMANDS.md](RUN_COMMANDS.md) after an edit.
