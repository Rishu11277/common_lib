# Rockstar_lib.py End-User API Manifest

Use this manifest when writing end-user robot programs that import and use the `RW` class from `Rockstar_lib.py`.

## INSTALL ON THE HUB

Run `bioglow/robots/library_exporter.py` as a program on the SPIKE hub to install `Rockstar_lib.py`. In a mission program, import the class with `from Rockstar_lib import RW`, then call movement methods on your robot instance.

Edit `Rockstar_lib.py` and push your commit to GitHub. The **Sync library exporter** workflow rebuilds `library_exporter.py`, checks that it installs the exact source, and commits it to the same branch if the file changed. This works for commits made in the GitHub web editor, too. After the workflow finishes, use the exporter from that branch.

## COMPETITION MISSION SELECTORS

Run `missions_left.py` or `missions_right.py` for the corresponding home base. Each starts at A. Use the left and right arrows to change the letter, then press the Bluetooth button to run that selection. The selector stays open after each run.

| Selection from startup | Left home base | Right home base |
|---|---|---|
| A | 2 → 3 → 1 | 7 → 6 → 11 |
| B | 3 only | 13 → 12 |
| C | 1 only | 15 only |
| D | Unassigned | 7 only, then reverse to base |
| E | Unassigned | 6 → 11 rerun |
| F | Unassigned | 11 only rerun |
| One step left from A (N) | Display right sensor reflection | Set black threshold to right sensor reflection + 5 |
| Two steps left from A (M) | Unassigned | Display right sensor reflection |

The right-home menu calls `robot.calibrateBlackLine()` and shows the resulting threshold. The reflection check in either menu shows the current reading from `robot.readReflection()`. Calibration applies to the active robot for the rest of the program.

The left and right competition routes express straight travel in centimeters. Each target is the original wheel rotation count multiplied by 19.6035381584 cm per rotation, rounded to the nearest 0.05 cm. For example, Mission 1’s 4.76-rotation opening drive is 93.30 cm. Arc radii stay in centimeters, turns use degrees, and attachment travel uses motor degrees.

The team’s individual practice programs are in `practice/`. The archived `ZZZ_ML` contained conflicting startup routines. Its distinct alternatives are available as callable routes in `practice/left_variants.py`.

To check the competition routes, defaults, calibration, and installer on a computer, run `python3 -B -m unittest discover -s bioglow/robots/tests -v` from the repository root.

## IMPORT

```python
from hub import port
import runloop
import color
from Rockstar_lib import RW
```

## BASIC SETUP

Create the robot inside `main()` and pair its configured drive motors before the first movement.

```python
robot = RW(robot="Misty", leftMotorPort=port.A, rightMotorPort=port.B)
robot.initializeRobot()
```

`initializeRobot()` returns a dictionary with `name`, `mainPortLeft`, and `mainPortRight`. To zero the gyro heading and both drive encoders, call `robot.resetEverything()`. To start a message on the hub display, use `await robot.displayMessage("Go")`.

## Byron features on the RW class

The original competition library exposed 23 public operations. Each has a direct class equivalent. The sign of a travel distance selects forward or reverse, and the sign of a turn angle selects right or left at forward speed. [Byron reference revision](https://github.com/byronrockstars/common_lib/tree/9d53bfa4bc552cded03894c0fde8bee9ae463121/edu/byron/bioglow)

| Original operation | Call on `robot` |
|---|---|
| Initialize, reset, display | `initializeRobot()`, `resetEverything()`, `displayMessage(text)` |
| Drive forward or backward | `moveForward(distance)` |
| Drive forward or backward with gyro correction | `moveStraightGyro(distance)` |
| Pivot or spin in either direction | `turn(degrees, turnType="PIVOT")` or `"SPIN"` |
| Proportional pivot or spin in either direction | `proportionalTurn(degrees, turnType="PIVOT")` or `"SPIN"` |
| Arc right or left | `arcTurn(radiusInCm, degrees)` |
| Find a line, then align a second sensor | `moveStraightUntilLine(lineColor)`, `getSecondLightSensorOnLine(lineColor)` |
| Square up on a specified line or a black line | `squareUpOnLine(lineColor)`, including `color.BLACK` |
| Square up against a wall | `squareUpOnWall()` |
| Follow either edge of a black line | `pidBlackLineFollow(distance, sensorPort, midpoint, edge)` |

## CREATE THE ROBOT

```python
robot = RW(
    robot="Misty",
    leftMotorPort=port.A,
    rightMotorPort=port.B,
    leftSensorPort=port.E,
    rightSensorPort=port.F,
    wheelBaseInCentimeters=8.8,
    acceleration=27.25,
    deceleration=54.45,
    brakeStartPercentage=0.9,
    correctionMultiplier=-3.5,
    debug=True,
    CENTIMETERS=True,
)
```

Every parameter is optional. The values above are the defaults.

| Parameter | Meaning |
|---|---|
| `robot` | Name shown in debug output |
| `leftMotorPort`, `rightMotorPort` | Drive motor ports |
| `leftSensorPort`, `rightSensorPort` | Light sensor ports used by line functions |
| `wheelBaseInCentimeters` | Distance between the centers of the two tires |
| `acceleration`, `deceleration` | Default acceleration and deceleration in cm/s² |
| `brakeStartPercentage` | Fraction of a gyro move (0 to 1) after which braking starts |
| `correctionMultiplier` | Gyro drift correction strength. Must be negative. Typical values are -1 to -5 |
| `CENTIMETERS` | `True` uses centimeters for distance inputs and travel logs. `False` uses wheel rotations |
| `debug` | `True` prints movement diagnostics and enables `thatWasEasy()`. `False` keeps input validation errors enabled |

If you pair the drive motors yourself with `motor_pair.pair()`, use the same two motor ports configured on the robot.

## DEBUG OUTPUT

With `debug=True`, movement methods print their name, inputs, measured results, and elapsed time in seconds.

```
[Misty] Turn
[Type] SPIN
[Degrees] 90
[Velocity] 30
[Actual Degrees Turned] 90.4
[Time] 0.62
```

If input validation fails, the method prints the validation errors and returns before moving, even with `debug=False`.

```
[Misty] Turn
[Type] BAD
[Degrees] 200
[Velocity] 150
[Error] Turn type must be PIVOT or SPIN, got BAD
[Error] Degrees must be -179 to 179 and not 0, got 200
[Error] Velocity magnitude must be 1 to 100, got 150
[Time] 0.00
```

## UNITS

- **Velocity** is a percentage of `RW.WHEEL_MAX_VELOCITY`. Select a speed that produces at least one motor degree per second. Gyro and PID corrections respect the configured wheel-speed limit.
- **Acceleration and deceleration** use cm/s² in both distance modes. Normal movement defaults are 27.25 cm/s² acceleration and 54.45 cm/s² deceleration. Wall squaring defaults to 54.45 cm/s² for both.
- **Travel distance** is in centimeters by default for `RW`. Set `CENTIMETERS=False` for a program that uses wheel rotations. Positive distances drive forward and negative distances drive backward. The existing `rotations` keyword for distance-based methods follows the selected unit.
- **Turn degrees** are relative to the starting heading. The allowed range is -179 to 179, excluding 0. At positive speed, positive angles turn right and negative angles turn left. Passing a negative speed to `turn()` or `arcTurn()` reverses the heading change.

With the standard wheels, settings in 0.05 cm/s² steps range from 0.05 to 544.55 cm/s². `RW` uses the configured wheel circumference to convert each rate to the nearest motor setting.

To migrate a program, multiply its old acceleration or deceleration in °/s² by the wheel circumference in cm and divide by 360. With the standard wheel circumference of 19.6035381584 cm, 500 °/s² rounds to 27.25 cm/s². Run the updated `library_exporter.py` on the hub before running the converted mission and practice programs.

## MOVEMENT

Move straight without gyro correction.

```python
await robot.moveForward(distance)
```

Examples:

```python
await robot.moveForward(39.2, velocityPercentage=50)
await robot.moveForward(-39.2, velocityPercentage=50)
```

Optional settings:

```python
await robot.moveForward(distance, velocityPercentage, acceleration=27.25, deceleration=54.45)
```

| Input | Allowed values |
|---|---|
| `distance` | Any number except 0, in the selected unit |
| `velocityPercentage` | 1 to 100. Default 25 |
| `acceleration`, `deceleration` | Default to the values set on the `RW` instance |

Move straight with gyro correction. Braking slows the robot toward 10% of maximum wheel speed. If the requested cruise speed is already lower, it stays at that speed.

```python
await robot.moveStraightGyro(distance)
```

Examples:

```python
await robot.moveStraightGyro(58.8, velocityPercentage=60)
await robot.moveStraightGyro(-9.8, velocityPercentage=30)
```

Optional settings:

```python
await robot.moveStraightGyro(distance, velocityPercentage, acceleration=27.25, brakeStartPercentage=0.9, correctionMultiplier=-3.5)
```

| Input | Allowed values |
|---|---|
| `distance` | Any number except 0, in the selected unit |
| `velocityPercentage` | -100 to 100, excluding 0. Default 25. `distance` sets direction |
| `brakeStartPercentage` | 0 to 1. Defaults to the value set on the `RW` instance |
| `correctionMultiplier` | Negative. Defaults to the value set on the `RW` instance |
| `acceleration` | Defaults to the value set on the `RW` instance |

Square up against a wall by driving for a set time.

```python
await robot.squareUpOnWall()
```

Optional settings:

```python
await robot.squareUpOnWall(seconds=1.0, velocityPercentage=100, acceleration=54.45, deceleration=54.45)
```

`seconds` must be greater than 0. `velocityPercentage` accepts -100 to 100, excluding 0. Use a negative value to back into a wall.

```python
await robot.squareUpOnWall(seconds=0.8, velocityPercentage=-50)
```

## TURN

All turns use the gyro and reset the heading to 0 before turning.

Use a pivot or spin turn.

```python
await robot.turn(degrees)
```

| `turnType` | What happens |
|---|---|
| `"PIVOT"` | One wheel moves, the other stays stopped |
| `"SPIN"` | Both wheels move in opposite directions |

Examples:

```python
await robot.turn(90, 30, "SPIN")
await robot.turn(-45, 40, "PIVOT")
```

`turnType` defaults to `"PIVOT"`. Pivot and spin turns default to 25% velocity. An explicit `velocityPercentage` accepts 1 to 100 for forward wheel power or -100 to -1 for reverse.

Arc turn along a curve with a set radius:

```python
await robot.arcTurn(radiusInCm, degrees)
```

Examples:

```python
await robot.arcTurn(8.8, 45, velocityPercentage=40)  # Mission 1 (Drone Survey)
await robot.arcTurn(20, 90)
await robot.arcTurn(20, -90, velocityPercentage=30)
await robot.arcTurn(42, 85, velocityPercentage=-50)
```

| Input | Allowed values |
|---|---|
| `radiusInCm` | 0 or more. 0 equals a spin turn |
| `velocityPercentage` | -100 to 100, not 0. Default 20. Negative drives backward |

Mission 1 uses an 8.8 cm centerline radius. With an 8.8 cm wheel track, the target radii are 13.2 cm for the outer wheel and 4.4 cm for the inner wheel. The arc helper sends steering 33, the closest whole-number setting for the original 3:1 speed ratio. [SPIKE steering measurements, section 3.6](https://doi.org/10.3390/robotics14100145)

The angle sets the steering direction, and the arc finishes when the magnitude of the gyro angle reaches the target. Reversing velocity keeps the steering value and reverses the heading change. [Original arc implementation](https://github.com/byronrockstars/common_lib/blob/9d53bfa4bc552cded03894c0fde8bee9ae463121/edu/byron/bioglow/rockstar_lib.py#L84)

Proportional turn that slows down near the target for better accuracy:

```python
await robot.proportionalTurn(degrees)
```

Examples:

```python
await robot.proportionalTurn(90, "SPIN")
await robot.proportionalTurn(-45, "PIVOT", velocityPercentage=40, timeout=3)
```

| Input | Allowed values |
|---|---|
| `turnType` | `"PIVOT"` or `"SPIN"`. Default `"PIVOT"` |
| `velocityPercentage` | 1 to 100. Default is 40 for PIVOT, 30 for SPIN |
| `timeout` | More than 0 seconds. Default 2.0 |

If the turn reaches the timeout, it stops. With `debug=True`, it prints `[Result] Timed Out`.

## LINE DETECTION

To calibrate on the field, place the configured right sensor over the black line. `calibrateBlackLine()` reads it once, stores the reading plus five as the black threshold for both sensors, and returns that threshold. `readReflection()` returns the raw reading. Both methods are synchronous and accept an optional sensor port.

```python
reading = robot.readReflection()
threshold = robot.calibrateBlackLine()
leftReading = robot.readReflection(port.E)
```

The two-sensor methods use the ports configured on the robot, E for left and F for right by default. Any of these methods accepts `leftLightSensorPort` and `rightLightSensorPort` keywords to override either sensor for a single call. Line color must be `color.BLACK` or `color.WHITE`.

Move straight until a light sensor finds the line:

```python
triggeredSensorPort = await robot.moveStraightUntilLine(lineColor)
```

Move straight with gyro correction until a light sensor finds the line:

```python
triggeredSensorPort = await robot.moveStraightUntilLineGyro(lineColor)
```

Examples:

```python
await robot.moveStraightUntilLine(color.BLACK, velocityPercentage=30)
await robot.moveStraightUntilLineGyro(color.WHITE, bothSensorsOnLine=True)
```

Optional settings:

```python
await robot.moveStraightUntilLine(lineColor, bothSensorsOnLine=False, velocityPercentage=25, acceleration=27.25)
await robot.moveStraightUntilLineGyro(lineColor, bothSensorsOnLine=False, velocityPercentage=25, acceleration=27.25, correctionMultiplier=-3.5)
```

- `bothSensorsOnLine=True` waits until both sensors see the line at the same time.
- `velocityPercentage` accepts -100 to 100, excluding 0. Default 25. Negative values drive backward.
- Both return a sensor port. They return the port from the sample that triggered the stop. When both sensors detect the line together, the left sensor takes priority. If input validation fails, they return `-1`.
- `acceleration` and the gyro method’s `correctionMultiplier` default to the values set on the `RW` instance.

Once one sensor has found the line, hold that side still and pivot until the other sensor sees the same color. The default velocity is 25% and acceleration comes from the robot.

```python
await robot.getSecondLightSensorOnLine(color.BLACK)
await robot.getSecondLightSensorOnLine(color.WHITE, leftLightSensorPort=port.C, rightLightSensorPort=port.D)
```

Square up on a line. Each wheel stops when its sensor sees the line.

```python
await robot.squareUpOnLine(lineColor)
```

Examples:

```python
await robot.squareUpOnLine(color.BLACK)
await robot.squareUpOnLine(color.WHITE, velocityPercentage=10)
```

Optional settings:

```python
await robot.squareUpOnLine(lineColor, velocityPercentage=15, acceleration=27.25)
```

`velocityPercentage` accepts -100 to 100, excluding 0. Default 15. Negative values drive backward. `acceleration` defaults to the value set on the `RW` instance.

For best results, run slowly, back off the line, and run it a second time.

Follow a black line using PID correction. Positive distances move forward and negative distances move backward. Keep `velocityPercentage` positive for either direction.

```python
await robot.pidBlackLineFollow(distance, sensorPort, midPointReflectionPercentage, edgeToFollow)
```

Example:

```python
await robot.pidBlackLineFollow(27.45, port.F, 60, RW.BLACK_LINE_LEFT_EDGE, proportionalCoef=0.1, derivativeCoef=3.0, velocityPercentage=8)
await robot.pidBlackLineFollow(-27.45, port.F, 60, RW.BLACK_LINE_LEFT_EDGE, proportionalCoef=0.1, derivativeCoef=3.0, velocityPercentage=8)
```

Optional settings:

```python
await robot.pidBlackLineFollow(
    distance,
    sensorPort,
    midPointReflectionPercentage,
    edgeToFollow,
    proportionalCoef=0.15,
    integralCoef=0.0,
    derivativeCoef=0.0,
    velocityPercentage=10,
    acceleration=27.25,
)
```

| Input | Allowed values |
|---|---|
| `midPointReflectionPercentage` | 0 to 100. Average of the black and white readings |
| `edgeToFollow` | `RW.BLACK_LINE_LEFT_EDGE` or `RW.BLACK_LINE_RIGHT_EDGE` |
| `velocityPercentage` | 1 to 100. Default 10 |
| `acceleration` | Defaults to the value set on the `RW` instance |

Tune P first, then D, then I last.

## CLASS CONSTANTS

Change these on the class to set shared defaults. You can override a setting on an individual robot.

| Constant | Default | Meaning |
|---|---|---|
| `WHEEL_CIRCUMFERENCE_IN_CENTIMETERS` | 19.6035381584 | Travel per full wheel rotation |
| `WHEEL_MAX_VELOCITY` | 1110 | Max wheel speed that 100% maps to |
| `LIGHT_REFLECTIONS` | `{"BLACK": 25, "WHITE": 95}` | Black is detected below 25 and white above 95 |
| `LOOP_DELAY_MS` | 10 | Milliseconds between gyro line-search updates and idle menu polls |
| `PID_LOOP_DELAY_MS` | 0 | Delay between PID updates in milliseconds. Zero yields to the run loop with no added delay |
| `YAW_RESET_DELAY` | 0.1 | Seconds to let the gyro settle in `turn()`, `arcTurn()`, `proportionalTurn()`, and `moveStraightUntilLineGyro()` |
| `PROPORTIONAL_TURN` | See file | Min power, max power, divisor, and default velocity for proportional turns |
| `DEFAULTS` | See file | Default values for optional parameters |

Example:

```python
RW.LIGHT_REFLECTIONS["BLACK"] = 20
```

Each robot copies `RW.LIGHT_REFLECTIONS` when created. Set class defaults before creating robots, or set `robot.LIGHT_REFLECTIONS["BLACK"]` to adjust one robot manually.

## COMPLETION SOUND

With `debug=True`, `thatWasEasy()` plays a short tune and prints `That was easy!`. With `debug=False`, the method returns immediately.

```python
await robot.thatWasEasy()
await robot.thatWasEasy(missionNumber=3)
```

Pass an optional `missionNumber` to include it in the output.

## COMPLETE STARTER PROGRAM

```python
from hub import port
import runloop
import color
from Rockstar_lib import RW


async def main():
    robot = RW(robot="Misty", leftMotorPort=port.A, rightMotorPort=port.B)
    robot.initializeRobot()

    await robot.moveStraightGyro(39.2, velocityPercentage=50)
    await robot.proportionalTurn(90, "SPIN")
    await robot.moveStraightUntilLineGyro(color.BLACK)
    await robot.moveForward(-19.6, velocityPercentage=40)


runloop.run(main())
```

## IMPORTANT NOTES

All movement methods and `thatWasEasy()` are asynchronous. Call them with `await` from inside an `async` function.

```python
await robot.moveForward(19.6, velocityPercentage=50)
```

Creating the robot with `RW(...)` is a normal call and does not use `await`.

Run the whole program once with `runloop.run(main())`.

Gyro settling and feedback loops yield to the SPIKE run loop. Gyro line searches use `LOOP_DELAY_MS`. PID uses `PID_LOOP_DELAY_MS`. If the running coroutine is interrupted or a hardware call raises an exception during motion, the movement method attempts to stop the drive wheels. Proportional turns have a two-second default timeout. Other sensor-driven moves wait for their target or an interruption.

For timed and encoder-based pair moves, a firmware error or disconnect raises `OSError`. If the firmware reports that it canceled the command, the method raises `RuntimeError` and lets any replacement command continue. Wall-contact moves can finish with a stalled motor, as expected when the robot is pressed against the wall.
