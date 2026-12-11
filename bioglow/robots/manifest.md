# RW class reference

`RW` controls a SPIKE Prime drive base, its gyro, and two reflection sensors. One instance holds the robot’s port assignments, geometry, movement settings, and line calibration. Attachment motors in the competition programs are controlled directly through SPIKE’s `motor` module.

[Construction](#construction) · [Units](#units) · [Straight movement](#straight-movement) · [Turns](#turns) · [Line sensing](#line-sensing) · [Class constants](#class-constants) · [Mission selection](#mission-selection) · [Fault behavior](#fault-behavior)

## Construction

Run [library_exporter.py](library_exporter.py) as a SPIKE program on the hub. It installs [Rockstar_lib.py](Rockstar_lib.py), which exports `RW` and `LineTimeoutError`.

Whenever you change the library, copy all of `Rockstar_lib.py`, including its final newline. In `library_exporter.py`, find `ROCKSTAR_SOURCE` and replace the text between the triple quotes with your copy. Keep the quotes in place. Commit both files together, then run the updated exporter on each hub.

```python
from Rockstar_lib import RW

robot = RW()
robot.initializeRobot()
```

| Constructor parameter | Default | Meaning |
|---|---|---|
| `robot` | `"Misty"` | Name printed in movement reports |
| `leftMotorPort`, `rightMotorPort` | `port.A`, `port.B` | Drive motors, paired by `initializeRobot()` |
| `leftSensorPort`, `rightSensorPort` | `port.E`, `port.F` | Reflection sensors, in left/right order |
| `wheelBaseInCentimeters` | `8.8` | Center-to-center wheel spacing used to calculate arc steering |
| `acceleration`, `deceleration` | `27.25`, `54.45` | Default drive rates in cm/s². Wall squaring has its own defaults. |
| `brakeStartPercentage` | `0.9` | Fraction of a gyro drive completed before braking begins, from 0 to 1 |
| `correctionMultiplier` | `-3.5` | Negative multiplier for gyro heading correction |
| `debug` | `True` | Print movement measurements and enable the completion tune |
| `CENTIMETERS` | `True` | Interpret travel distances as centimeters. Set to `False` for wheel rotations. |

Constructor arguments are listed in positional order. Ports must be SPIKE hub ports A–F.

**Calling convention.** Method signatures below use `async` for calls that require `await`. A parameter default of `None` selects the current robot or class setting. Movement methods return `None` unless a return value is specified.

| Setup or feedback method | Effect and return value |
|---|---|
| `initializeRobot()` | Pairs the configured drive motors as SPIKE pair 1. Returns a dictionary with `name`, `mainPortLeft`, and `mainPortRight`. |
| `resetEverything()` | Zeros gyro yaw and both drive encoders. Calibration and movement settings persist. |
| `async displayMessage(messageToDisplay)` | Starts displaying the string form of the value on the hub matrix. |
| `async thatWasEasy(missionNumber=None)` | Plays the completion tune and prints a message when debugging is enabled. An optional mission number is included in the output. |
| `async RW.runProgram(program)` | Runs an async, zero-argument entry point with fault handling. Pass the function itself, as in `runloop.run(RW.runProgram(main))`. |

## Units

| Quantity | Convention |
|---|---|
| Straight travel | A finite, nonzero `distance` in the active unit. Positive drives forward, negative drives backward. The legacy keyword `rotations=` uses the same active unit. |
| Wheel speed | `velocityPercentage` is a percentage of `WHEEL_MAX_VELOCITY`. At the standard 1,110 motor degrees/s, 40% requests 444 degrees/s before correction. |
| Acceleration and deceleration | Positive cm/s² in either distance mode. Multiply by 360 and divide by wheel circumference in cm to obtain motor degrees/s². The rounded firmware setting must be 1–10,000. |
| Turn angle | Relative degrees from the start of the turn, from −179 to 179, excluding zero. With forward wheel power, positive turns right and negative turns left. |
| Arc radius | Centimeters from the arc center to the midpoint between the wheels, in either distance mode. |
| Time | Seconds for movement durations and timeouts. Constants ending in `_MS` use milliseconds. |

Competition straight-drive targets, including the left variants, are rounded to the nearest **0.05 cm**. This is a route convention. The class also accepts finer distances.

## Straight movement

### `moveForward`

```text
async moveForward(distance, velocityPercentage=None, acceleration=None, deceleration=None)
```

Uses the paired motors’ encoder command and brakes at the end. Speed defaults to 25% and accepts 1–100. Use a negative distance to reverse. Both rates default to the instance settings.

### `moveStraightGyro`

```text
async moveStraightGyro(
    distance, velocityPercentage=None, acceleration=None, brakeStartPercentage=None,
    correctionMultiplier=None
)
```

Zeros yaw and the right encoder, then uses the right encoder for distance and yaw for steering correction. Speed defaults to 25%. Either speed sign is accepted, but the distance determines direction. Once travel passes `brakeStartPercentage`, speed falls toward 10% of maximum wheel speed, capped at the requested cruise speed. Acceleration, brake start, and correction default to the instance settings.

### `squareUpOnWall`

```text
async squareUpOnWall(
    seconds=None, velocityPercentage=None, acceleration=None, deceleration=None
)
```

Runs both wheels for a fixed duration and brakes. Defaults are 1 second, 100% forward speed, and 54.45 cm/s² for both rates. Negative speed backs into the wall. Wall contact can stall the motors before time expires.

## Turns

All three methods reset gyro yaw and allow it to settle before moving. A pivot drives one wheel while holding the other still. A spin drives the wheels in opposite directions.

### `turn`

```text
async turn(degrees, velocityPercentage=None, turnType=None)
```

Uses constant power until the magnitude of the gyro angle reaches the target. Defaults to a pivot at 25%. Accepts speed magnitudes of 1–100. Negative speed reverses the heading change.

### `proportionalTurn`

```text
async proportionalTurn(degrees, velocityPercentage=None, turnType=None, timeout=None)
```

Scales power with the remaining angle, subject to the selected turn type’s minimum and maximum power. The default pivot uses 40% velocity and the default spin uses 30%. Explicit velocity accepts 1–100. The timeout defaults to 2 seconds and must be positive. **On timeout the wheels stop and the method returns normally**. Debug output records `Timed Out`, so the next mission command can still run.

### `arcTurn`

```text
async arcTurn(radiusInCm, degrees, velocityPercentage=None)
```

Uses wheel spacing and radius to calculate an integer steering command. Radius zero produces a spin. A radius large enough to round steering to zero is rejected. Speed defaults to 20%. Negative speed runs the arc backward and reverses the heading change. Mission 1 uses `await robot.arcTurn(8.8, 45, velocityPercentage=40)`.

## Line sensing

`readReflection(sensorPort=None)` returns a raw reflection reading from the specified port or the configured right sensor. `calibrateBlackLine(sensorPort=None)` samples that sensor once, stores the reading plus five as this robot’s black threshold, and returns the threshold. Both calls are synchronous. The threshold applies to both sensors.

The four two-sensor movements accept `color.BLACK` or `color.WHITE`. Black requires a reading **below** the black threshold (default 25). White requires a reading **above** the white threshold (default 95). Each sensor port can be overridden for one call. Speed is signed, so negative speed approaches the line in reverse. Signed line and wall speeds must be nonzero, within ±100%, and produce at least one motor degree per second. Acceleration for line movements defaults to the robot’s configured rate.

### `moveStraightUntilLine`

```text
async moveStraightUntilLine(
    lineColor, bothSensorsOnLine=False, velocityPercentage=None, acceleration=None,
    leftLightSensorPort=None, rightLightSensorPort=None, timeout=None
)
```

Drives straight at 25% by default. Returns the port that triggered the stop, giving the left sensor priority if both detect the line together. With `bothSensorsOnLine=True`, both must detect it in the same check. The default 10-second deadline raises `LineTimeoutError`.

### `moveStraightUntilLineGyro`

```text
async moveStraightUntilLineGyro(
    lineColor, bothSensorsOnLine=False, velocityPercentage=None, acceleration=None,
    correctionMultiplier=None, leftLightSensorPort=None, rightLightSensorPort=None
)
```

Uses the same trigger and return rules, with gyro heading correction and a default speed of 25%. Resets yaw and the right encoder at the start. This method has no built-in deadline.

### `getSecondLightSensorOnLine`

```text
async getSecondLightSensorOnLine(
    lineColor, velocityPercentage=None, acceleration=None, leftLightSensorPort=None,
    rightLightSensorPort=None
)
```

Intended for a robot with one sensor already on the line. If the left sensor sees the line, it holds the left wheel and pivots the right side onto it. Otherwise it holds the right wheel and moves the left side. Default speed is 25%. It waits until the moving sensor detects the line.

### `squareUpOnLine`

```text
async squareUpOnLine(
    lineColor, velocityPercentage=None, acceleration=None, leftLightSensorPort=None,
    rightLightSensorPort=None, timeout=None
)
```

Starts both wheels and stops each one independently the first time its sensor sees the line. The two readings can occur at different times. Default speed is 15%. The default 5-second deadline raises `LineTimeoutError`, including when only one side has arrived.

### `pidBlackLineFollow`

```text
async pidBlackLineFollow(
    distance, sensorPort, midPointReflectionPercentage, edgeToFollow,
    proportionalCoef=None, integralCoef=None, derivativeCoef=None,
    velocityPercentage=None, acceleration=None
)
```

Follows one edge using the specified sensor and signed travel distance. Use `RW.BLACK_LINE_LEFT_EDGE` or `RW.BLACK_LINE_RIGHT_EDGE`. The midpoint is a reflection percentage from 0 to 100, typically halfway between measured black and white. The defaults are P = 0.15, I = 0, D = 0, and speed = 10%. Velocity accepts 1–100%. Keep speed positive for reverse travel and use a negative distance. The integral accumulates per update and the derivative uses the difference between successive readings, so changing the update interval can affect tuning.

## Class constants

| Setting | Default | Effect |
|---|---|---|
| `WHEEL_CIRCUMFERENCE_IN_CENTIMETERS` | 19.6035381584 | Physical travel per wheel revolution. Used for distance and rate conversion. |
| `WHEEL_MAX_VELOCITY` | 1,110 degrees/s | Speed corresponding to 100%. `MOTOR_MAX_VELOCITIES` lists small (660), medium (1,110), and large (1,050) motors. |
| `MAX_VELOCITY_PERCENTAGE`, `MAX_MOTOR_ACCELERATION` | 100%, 10,000 degrees/s² | Public limits used during validation. |
| `END_SPEED_PERCENTAGE` | 0.1 | Fraction of maximum wheel speed used for final gyro braking. |
| `YAW_RESET_DELAY` | 0.1 s | Settling delay for turns and gyro line searches. |
| `LOOP_DELAY_MS`, `PID_LOOP_DELAY_MS` | 10 ms, 0 ms | Gyro line-search and idle menu interval, and PID interval respectively. Zero yields to the run loop. |
| `INTEGRAL_LIMIT` | 100 | Maximum absolute accumulated PID error. |
| `LIGHT_REFLECTIONS` | Black 25, white 95 | Each new instance copies the thresholds. Calibration changes that instance. |
| `PROPORTIONAL_TURN` | Pivot: 0.15–0.40, divisor 40. Spin: 0.10–0.35, divisor 60. | Bounds are fractions of maximum wheel speed. A larger divisor reduces power for the same heading error until minimum power is reached. |
| `DEFAULTS` | Effective values listed with each method | Shared dictionary for optional speeds, turn type, timeouts, wall settings, and PID gains. |

Per-call keywords affect one move. To change a dictionary default for a single robot, copy the dictionary before editing it. For example, `robot.DEFAULTS = dict(robot.DEFAULTS)` followed by `robot.DEFAULTS["LINE_TIMEOUT"] = 6.0` sets that robot’s non-gyro line-search timeout to six seconds.

## Mission selection

### `selectMission`

```text
async selectMission(missions, calibrate=False)
```

Each entry maps a letter to an async route function and a button color, for example `{"A": (runMission2_3_1, color.GREEN)}`. The selector passes its own robot instance to the route. It starts at A. The arrows cycle through A–N and the Bluetooth button runs the displayed selection. After a route finishes, the menu stays open.

| Letter | [Left home base](missions_left.py) | [Right home base](missions_right.py) |
|---|---|---|
| A | 2 → 3 → 1 | 7 → 6 → 11 |
| B | 3 only | 13 → 12 |
| C | 1 only | 15 only |
| D | — | 7 only, then reverse to base |
| E | — | 6 → 11 rerun |
| F | — | 11 only rerun |
| M | — | Display right sensor reflection |
| N | Display right sensor reflection | Calibrate black and display the threshold |

With `calibrate=False`, N is reserved for reflection. With `calibrate=True`, M is reserved for reflection and N for calibration. Other unassigned slots use white lights.

**Route names.** Left covers Drone Survey (1), Exploding Seeds (2), and Flip the Rock (3). Right covers Leafcutter Frenzy (6), Humongous Fungus (7), Window to the Past (11), Forest Elder (12), Keystone Species (13), and Biocentric Architecture (15).

**Unassigned variants.** The left file also defines `runMission1Variant`, `runMission2Variant`, and `runMission2and3Variant`. The combined variant runs Flip the Rock first. The right file defines `runMission7LineApproach` and `runMission7GyroApproach`. All five use the competition robot’s centimeter mode.

## Fault behavior

| Event | What the caller observes |
|---|---|
| Invalid movement parameter | Validation raises `ValueError` before motion. Movement reports identify the rejected parameter even with `debug=False`. |
| Timed line search or line squaring expires | The method stops the drive and raises `LineTimeoutError`. A proportional-turn timeout instead returns normally. |
| Firmware reports a drive error or disconnect | A timed or encoder-based motor-pair move raises `OSError`. A canceled command raises `RuntimeError`. |
| Exception inside a selected mission or sensor shortcut | The selector attempts to stop all motors, shows X with red hub lights, prints the letter and error, and accepts another selection. |
| Exception escapes a standalone program | `RW.runProgram` attempts the same cleanup and fault indication, then re-raises the exception. |

With debugging enabled, movement reports include the method name, resolved inputs, measured results, and elapsed seconds. With debugging disabled, fault handling remains active.

[Original Byron competition library](https://github.com/byronrockstars/common_lib/tree/9d53bfa4bc552cded03894c0fde8bee9ae463121/edu/byron/bioglow)
