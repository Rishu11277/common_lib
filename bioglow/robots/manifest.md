# Rockstar_lib.py End-User API Manifest

Use this manifest when writing end-user robot programs that import and use the `RW` class from `Rockstar_lib.py`.

## INSTALL ON THE HUB

Run `bioglow/robots/library_exporter.py` as a program on the SPIKE hub to install both modules. The refactored missions import `Rockstar_lib`. Existing programs can keep `import Combined as RW` and use the original function names and keyword arguments.

After editing `Rockstar_lib.py` or `Combined.py`, rebuild the exporter on your computer from the repository root, then run the updated exporter on the hub.

```sh
python3 bioglow/robots/build_exporter.py
```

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

Right-home calibration applies to the robot running that selector for the rest of the program. A newly started mission program uses the default black threshold of 25.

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

## CREATE THE ROBOT

```python
robot = RW(
    robot="Misty",
    leftMotorPort=port.A,
    rightMotorPort=port.B,
    leftSensorPort=port.E,
    rightSensorPort=port.F,
    wheelBaseInCentimeters=8.8,
    acceleration=500,
    deceleration=1000,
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
| `acceleration`, `deceleration` | Default acceleration and deceleration for movement |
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
[Error] Turn type must be PIVOT or SPIN or CAR, got BAD
[Error] Degrees must be -179 to 179 and not 0, got 200
[Error] Velocity magnitude must be 1 to 100, got 150
[Time] 0.00
```

## UNITS

- **Velocity** is a percentage of `RW.WHEEL_MAX_VELOCITY`.
- **Travel distance** is in centimeters by default for `RW`. Set `CENTIMETERS=False` for a program that uses wheel rotations. The legacy `Combined` movement and PID functions take travel distances in wheel rotations. Positive distances drive forward and negative distances drive backward. The existing `rotations` keyword for distance-based methods follows the selected unit.
- **Turn degrees** are relative to the starting heading. The allowed range is -179 to 179, excluding 0. At positive speed, positive angles turn right and negative angles turn left. Passing a negative speed to `turn()` or `arcTurn()` reverses the heading change.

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
await robot.moveForward(distance, velocityPercentage, acceleration=500, deceleration=1000)
```

| Input | Allowed values |
|---|---|
| `distance` | Any number except 0, in the selected unit |
| `velocityPercentage` | 1 to 100. Default 25 |
| `acceleration`, `deceleration` | Default to the values set on the `RW` instance |

Move straight with gyro correction. The braking calculation uses 10% of maximum wheel speed as its floor. A move that starts below that speed can speed up during braking.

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
await robot.moveStraightGyro(distance, velocityPercentage, acceleration=500, brakeStartPercentage=0.9, correctionMultiplier=-3.5)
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
await robot.squareUpOnWall(seconds=1.0, velocityPercentage=100, acceleration=1000, deceleration=1000)
```

`seconds` must be greater than 0. `velocityPercentage` accepts -100 to 100, excluding 0. Use a negative value to back into a wall.

```python
await robot.squareUpOnWall(seconds=0.8, velocityPercentage=-50)
```

## TURN

All turns use the gyro and reset the heading to 0 before turning.

Pivot, spin, or car turn:

```python
await robot.turn(degrees)
```

| `turnType` | What happens |
|---|---|
| `"PIVOT"` | One wheel moves, the other stays stopped |
| `"SPIN"` | Both wheels move in opposite directions |
| `"CAR"` | Outer wheel at 75% and inner wheel at 25% of the velocity |

Examples:

```python
await robot.turn(90, 30, "SPIN")
await robot.turn(-45, 40, "PIVOT")
await robot.turn(45, 50, "CAR")
```

`turnType` defaults to `"PIVOT"`. Pivot and spin turns default to 25% velocity. With `turnType="CAR"`, the default is 554 degrees per second, which commands the outer wheel at 415 and the inner wheel at 138 degrees per second. An explicit `velocityPercentage` accepts 1 to 100 for forward wheel power or -100 to -1 for reverse.

Arc turn along a curve with a set radius:

```python
await robot.arcTurn(radiusInCm, degrees)
```

Examples:

```python
await robot.arcTurn(20, 90)
await robot.arcTurn(20, -90, velocityPercentage=30)
await robot.arcTurn(42, 85, velocityPercentage=-50)
```

| Input | Allowed values |
|---|---|
| `radiusInCm` | 0 or more. 0 equals a spin turn |
| `velocityPercentage` | -100 to 100, not 0. Default 20. Negative drives backward |

The angle sets the steering direction, and the arc finishes when the magnitude of the gyro angle reaches the target. Reversing velocity keeps the steering value and reverses the heading change. [Original arc implementation](https://github.com/byronrockstars/common_lib/blob/9d53bfa4bc552cded03894c0fde8bee9ae463121/edu/byron/bioglow/Combined.py#L43)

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
await robot.moveStraightUntilLine(lineColor, bothSensorsOnLine=False, velocityPercentage=25, acceleration=500)
await robot.moveStraightUntilLineGyro(lineColor, bothSensorsOnLine=False, velocityPercentage=25, acceleration=500, correctionMultiplier=-3.5)
```

- `bothSensorsOnLine=True` waits until both sensors see the line at the same time.
- `velocityPercentage` accepts -100 to 100, excluding 0. Default 25. Negative values drive backward.
- Both return a sensor port. If the left sensor sees the line when the result is checked, they return its port. Otherwise they return the right sensor port. If input validation fails, they return `-1`.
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
await robot.squareUpOnLine(lineColor, velocityPercentage=15, acceleration=500)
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
    acceleration=500,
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
| `PID_LOOP_DELAY_MS` | 0 | Delay between PID updates in milliseconds. Zero samples continuously |
| `CAR_TURN_VELOCITY_DPS` | 554 | Base speed in degrees per second when a car turn omits velocity |
| `YAW_RESET_DELAY` | 0.1 | Seconds to wait after resetting yaw in `turn()`, `proportionalTurn()`, and `moveStraightUntilLineGyro()`. `arcTurn()` uses a fixed 0.1-second delay |
| `CAR_TURN_WHEEL_RATIOS` | `{"OUTER": 0.75, "INNER": 0.25}` | Wheel speeds for CAR turns |
| `PROPORTIONAL_TURN` | See file | Min power, max power, divisor, and default velocity for proportional turns |
| `DEFAULTS` | See file | Default values for optional parameters |

Example:

```python
RW.LIGHT_REFLECTIONS["BLACK"] = 20
```

The right-home menu stores a calibrated threshold on its own `RW` instance. Other instances keep their own calibration or the class default. Programs using `import Combined as RW` can still assign `RW.BLACK_LINE_LIGHT_REFLECTION = 20` to set the black threshold for subsequent legacy line calls.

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

`moveStraightUntilLineGyro()` yields between control updates. PID line following, gyro distance, proportional turning, and line squaring update continuously by default. Set `robot.PID_LOOP_DELAY_MS` to a positive number to yield between PID updates. `turn()`, `arcTurn()`, and `proportionalTurn()` pause synchronously after resetting yaw before starting the motors.
