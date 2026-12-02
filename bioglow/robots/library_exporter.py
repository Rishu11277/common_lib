# Generated from Rockstar_lib.py by build_exporter.py. GitHub Actions keeps this file in sync.
import os


def exportLibrary(filename, source):
    if isinstance(source, str):
        source = source.encode("utf-8")
    staged = filename + ".tmp"
    try:
        with open(staged, "wb") as output:
            if output.write(source) != len(source):
                raise OSError("Incomplete write to " + staged)
        os.rename(staged, filename)
    except OSError:
        try:
            os.remove(staged)
        except OSError:
            pass
        raise
    print("Installed", filename)


def readLibrary(filename="Rockstar_lib.py"):
    with open(filename) as library:
        print(library.read())


def deleteLibrary(filename="Rockstar_lib.py"):
    if filename in os.listdir("/flash"):
        os.remove(filename)


def readDirectory():
    print("Directory contents:", os.listdir("/flash"))


os.chdir("/flash")

exportLibrary('Rockstar_lib.py', rb'''"""SPIKE Prime robot controls. GitHub syncs this source into library_exporter.py."""

from hub import light_matrix, motion_sensor, port, sound
from math import isfinite
import hub
import runloop, motor, motor_pair, time, color_sensor, color

class RW:
    MOTOR_MAX_VELOCITIES = {"SMALL": 660, "MEDIUM": 1110, "LARGE": 1050}
    WHEEL_MAX_VELOCITY = MOTOR_MAX_VELOCITIES["MEDIUM"]
    LIGHT_REFLECTIONS = {"BLACK": 25, "WHITE": 95}
    BLACK_LINE_RIGHT_EDGE = "Right"
    BLACK_LINE_LEFT_EDGE = "Left"
    RANDOM = [(523, 60), (659, 60), (784, 60), (1047, 60), (1319, 60), (1568, 250)]
    RANDOM_OTHER = 100

    YAW_SCALE = -0.1
    YAW_RESET_DELAY = 0.1
    DEGREES_PER_ROTATION = 360
    WHEEL_CIRCUMFERENCE_IN_CENTIMETERS = 19.6035381584
    END_SPEED_PERCENTAGE = 0.1
    INTEGRAL_LIMIT = 100
    LOOP_DELAY_MS = 10
    PID_LOOP_DELAY_MS = 0
    MAX_VELOCITY_PERCENTAGE = 100
    _MAX_MOTOR_ACCELERATION = 10000  # SPIKE firmware limit in degrees/s^2
    MAX_TURN_DEGREES = 179

    TURN_TYPES = ("PIVOT", "SPIN")
    PROPORTIONAL_TURN_TYPES = TURN_TYPES
    PROPORTIONAL_TURN = {
        "PIVOT": {"MIN": 0.15, "MAX": 0.40, "DIVISOR": 40, "VELOCITY": 40},
        "SPIN":  {"MIN": 0.10, "MAX": 0.35, "DIVISOR": 60, "VELOCITY": 30},
    }

    DEFAULTS = {
        "ARC_VELOCITY": 20,
        "TURN_TIMEOUT": 2.0,
        "GENERAL_VELOCITY": 25,
        "TURN_TYPE": TURN_TYPES[0],
        "LINE_VELOCITY": 25,
        "SQUARE_UP_LINE_VELOCITY": 15,
        "WALL_SECONDS": 1.0,
        "WALL_VELOCITY": 100,
        "WALL_ACCELERATION": 54.45,
        "WALL_DECELERATION": 54.45,
        "PID_P": 0.15,
        "PID_I": 0.0,
        "PID_D": 0.0,
        "PID_VELOCITY": 10,
    }

    PORT_NAMES = "ABCDEF"
    LINE_COLOR_NAMES = {color.BLACK: "Black", color.WHITE: "White"}

    def __init__(self, robot="Misty", leftMotorPort=port.A, rightMotorPort=port.B, leftSensorPort=port.E, rightSensorPort=port.F,
                 wheelBaseInCentimeters=8.8, acceleration=27.25, deceleration=54.45, brakeStartPercentage=0.9, correctionMultiplier=-3.5, debug=True, CENTIMETERS=True):
        self.ROBOT_NAME = robot
        self.PORTS = {"LEFT_MOTOR": leftMotorPort, "RIGHT_MOTOR": rightMotorPort, "LEFT_SENSOR": leftSensorPort, "RIGHT_SENSOR": rightSensorPort}
        self.LIGHT_REFLECTIONS = dict(self.LIGHT_REFLECTIONS)
        self.WHEEL_BASE_IN_CENTIMETERS = wheelBaseInCentimeters
        self.ACCELERATION = acceleration
        self.DECELERATION = deceleration
        self.BRAKE_START_PERCENTAGE = brakeStartPercentage
        self.CORRECTION_MULTIPLIER = correctionMultiplier
        self.DEBUG = debug
        self.CENTIMETERS = CENTIMETERS

    def initializeRobot(self):
        leftPort, rightPort = self.PORTS["LEFT_MOTOR"], self.PORTS["RIGHT_MOTOR"]
        motor_pair.pair(motor_pair.PAIR_1, leftPort, rightPort)
        return {"name": self.ROBOT_NAME, "mainPortLeft": leftPort, "mainPortRight": rightPort}

    def resetEverything(self):
        motion_sensor.reset_yaw(0)
        motor.reset_relative_position(self.PORTS["LEFT_MOTOR"], 0)
        motor.reset_relative_position(self.PORTS["RIGHT_MOTOR"], 0)

    async def displayMessage(self, messageToDisplay):
        light_matrix.write(str(messageToDisplay))

    def readReflection(self, sensorPort=None):
        """Read reflected light from the configured right sensor or a specified port."""
        if sensorPort is None:
            sensorPort = self.PORTS["RIGHT_SENSOR"]
        return color_sensor.reflection(sensorPort)

    def calibrateBlackLine(self, sensorPort=None):
        """Set this robot's black line threshold five points above the reading."""
        threshold = self.readReflection(sensorPort) + 5
        self.LIGHT_REFLECTIONS["BLACK"] = threshold
        return threshold

    def __format(self, value):
        if isinstance(value, float) and isfinite(value):
            return str(round(value, 2))
        return str(value)

    def __portName(self, portNumber):
        if 0 <= portNumber < len(self.PORT_NAMES):
            return "Port " + self.PORT_NAMES[portNumber]
        return str(portNumber)

    def __colorName(self, lineColor):
        return self.LINE_COLOR_NAMES.get(lineColor, "Invalid (" + str(lineColor) + ")")

    def __printResults(self, functionName, inputs, results, startTime):
        if not self.DEBUG:
            return
        print("[" + self.ROBOT_NAME + "] " + functionName)
        for name, value in inputs + results:
            print("[" + name + "] " + self.__format(value))
        print("[Time] " + "{:.2f}".format(time.ticks_diff(time.ticks_ms(), startTime) / 1000))
        print("")

    def __printErrors(self, functionName, inputs, errors, startTime):
        print("[" + self.ROBOT_NAME + "] " + functionName)
        for name, value in inputs:
            print("[" + name + "] " + self.__format(value))
        for message in errors:
            print("[Error] " + message)
        print("[Time] " + "{:.2f}".format(time.ticks_diff(time.ticks_ms(), startTime) / 1000))
        print("")

    def __isNumber(self, value) -> bool:
        if isinstance(value, float):
            return isfinite(value)
        return isinstance(value, int) and not isinstance(value, bool)

    def __findErrors(self, *checks):
        return [message for message in checks if message]

    def __checkRange(self, name, value, low=None, high=None):
        if not self.__isNumber(value):
            return name + " must be a finite number, got " + str(value)
        if (low is not None and value < low) or (high is not None and value > high):
            if high is None:
                return name + " must be " + str(low) + " or more, got " + str(value)
            if low is None:
                return name + " must be " + str(high) + " or less, got " + str(value)
            return name + " must be " + str(low) + " to " + str(high) + ", got " + str(value)

    def __checkAbove(self, name, value, minimum):
        if not self.__isNumber(value) or value <= minimum:
            return name + " must be more than " + str(minimum) + ", got " + str(value)

    def __checkBelow(self, name, value, maximum):
        if not self.__isNumber(value) or value >= maximum:
            return name + " must be less than " + str(maximum) + ", got " + str(value)

    def __checkNotZero(self, name, value, maximum=None):
        if not self.__isNumber(value) or value == 0 or (maximum is not None and abs(value) > maximum):
            limit = "a number" if maximum is None else "-" + str(maximum) + " to " + str(maximum)
            return name + " must be " + limit + " and not 0, got " + str(value)

    def __checkOneOf(self, name, value, allowed):
        if value not in allowed:
            names = list(allowed.values()) if isinstance(allowed, dict) else list(allowed)
            return name + " must be " + " or ".join(str(n) for n in names) + ", got " + str(value)

    def __checkVelocity(self, velocityPercentage, allowNegative=False):
        if allowNegative:
            error = self.__checkNotZero("Velocity", velocityPercentage, self.MAX_VELOCITY_PERCENTAGE)
            if error:
                return error
            if abs(self.__percentageToUnits(velocityPercentage)) < 1:
                return "Velocity must produce at least 1 degree per second"
            return None
        return self.__checkRange("Velocity", velocityPercentage, 1, self.MAX_VELOCITY_PERCENTAGE)

    def __motorAcceleration(self, name, value, errors):
        """Convert wheel acceleration in cm/s^2 to the nearest motor degree/s^2."""
        circumference = self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS
        if not self.__isNumber(circumference) or circumference <= 0:
            errors.append("Wheel circumference must be a positive finite number in cm")
            return None
        if not self.__isNumber(value) or value <= 0:
            errors.append(name + " must be a positive finite number in cm/s^2")
            return None

        try:
            motorRate = value / circumference * self.DEGREES_PER_ROTATION
        except OverflowError:
            motorRate = float("inf")
        if 0.5 <= motorRate < self._MAX_MOTOR_ACCELERATION + 0.5:
            return int(motorRate + 0.5)
        cmPerDegree = circumference / self.DEGREES_PER_ROTATION
        if motorRate < 0.5:
            errors.append(name + " is too small to move this wheel. Use "
                          + str(cmPerDegree) + " cm/s^2 for the lowest motor setting.")
        else:
            errors.append(name + " exceeds the motor limit for this wheel. Use "
                          + str(self._MAX_MOTOR_ACCELERATION * cmPerDegree) + " cm/s^2 for the highest setting.")
        return None

    def __checkDegrees(self, degrees):
        return self.__checkNotZero("Degrees", degrees, self.MAX_TURN_DEGREES)

    def __toRotations(self, distance):
        if not self.CENTIMETERS:
            return distance
        rotations = distance / self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS
        # Keep conversion noise from shifting the encoder target by one degree.
        return round(rotations, 6) or rotations

    def __travelResult(self, degrees):
        rotations = degrees / self.DEGREES_PER_ROTATION
        if self.CENTIMETERS:
            return ("Actual Distance Traveled (cm)", rotations * self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS)
        return ("Actual Rotations Traveled", rotations)

    def __percentageToUnits(self, percentage):
        return self.WHEEL_MAX_VELOCITY * percentage/100

    def __yaw(self):
        return motion_sensor.tilt_angles()[0] * self.YAW_SCALE

    def __gyroCorrection(self, multiplier):
        # Above twice the speed limit both wheels already saturate, even at full cruise.
        limit = 2 * self.WHEEL_MAX_VELOCITY
        return int(min(max(self.__yaw() * multiplier, -limit), limit))

    def __driveCorrected(self, velocity, correction, motorAcceleration):
        limit = self.WHEEL_MAX_VELOCITY
        left = int(min(max(velocity + correction, -limit), limit))
        right = int(min(max(velocity - correction, -limit), limit))
        motor_pair.move_tank(motor_pair.PAIR_1, left, right, acceleration=motorAcceleration)

    async def __resetYaw(self):
        motion_sensor.reset_yaw(0)
        await runloop.sleep_ms(int(self.YAW_RESET_DELAY * 1000))

    def __turnCompleted(self, degrees) -> bool:
        return abs(self.__yaw()) >= abs(degrees)

    def __turnWheels(self, degrees, turnType, velocity):
        inner = -velocity if turnType == "SPIN" else 0
        left, right = (velocity, inner) if degrees > 0 else (inner, velocity)
        motor_pair.move_tank(motor_pair.PAIR_1, left, right)

    def __checkDriveStatus(self, status):
        # A canceled command may already have been replaced by another drive command.
        if status == motor.CANCELED:
            raise RuntimeError("Drive movement was canceled")
        if status in (motor.ERROR, motor.DISCONNECTED):
            motor_pair.stop(motor_pair.PAIR_1)
            raise OSError("Drive motor error or disconnection (status " + str(status) + ")")

    def __sensorPorts(self, leftPort, rightPort):
        return (self.PORTS["LEFT_SENSOR"] if leftPort is None else leftPort,
                self.PORTS["RIGHT_SENSOR"] if rightPort is None else rightPort)

    def __onLine(self, sensorPort, lineColor) -> bool:
        if lineColor == color.BLACK:
            return color_sensor.reflection(sensorPort) < self.LIGHT_REFLECTIONS["BLACK"]
        return color_sensor.reflection(sensorPort) > self.LIGHT_REFLECTIONS["WHITE"]

    def __lineTrigger(self, leftPort, rightPort, lineColor, bothSensorsOnLine):
        if self.__onLine(leftPort, lineColor):
            if not bothSensorsOnLine or self.__onLine(rightPort, lineColor):
                return leftPort
        elif not bothSensorsOnLine and self.__onLine(rightPort, lineColor):
            return rightPort
        return None

    def __sensorReadings(self, leftPort, rightPort):
        return [("Left Sensor Reflection", color_sensor.reflection(leftPort)), ("Right Sensor Reflection", color_sensor.reflection(rightPort))]

    async def turn(self, degrees, velocityPercentage=None, turnType=None) -> None:
        turnType = self.DEFAULTS["TURN_TYPE"] if turnType is None else turnType
        if velocityPercentage is None:
            velocityPercentage = self.DEFAULTS["GENERAL_VELOCITY"]
        callStartTime = time.ticks_ms()
        inputs = [("Type", turnType), ("Degrees", degrees), ("Velocity", velocityPercentage)]
        speedMagnitude = abs(velocityPercentage) if self.__isNumber(velocityPercentage) else velocityPercentage
        errors = self.__findErrors(
            self.__checkOneOf("Turn type", turnType, self.TURN_TYPES),
            self.__checkDegrees(degrees),
            self.__checkRange("Velocity magnitude", speedMagnitude, 1, self.MAX_VELOCITY_PERCENTAGE),
        )
        if errors:
            self.__printErrors("Turn", inputs, errors, callStartTime)
            return
        velocity = int(self.__percentageToUnits(velocityPercentage))

        await self.__resetYaw()
        try:
            self.__turnWheels(degrees, turnType, velocity)

            await runloop.until(lambda: self.__turnCompleted(degrees))
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Turn", inputs, [("Actual Degrees Turned", self.__yaw())], callStartTime)

    async def arcTurn(self, radiusInCm, degrees, velocityPercentage=None) -> None:
        if velocityPercentage is None:
            velocityPercentage = self.DEFAULTS["ARC_VELOCITY"]
        callStartTime = time.ticks_ms()
        inputs = [("Radius", radiusInCm), ("Degrees", degrees), ("Velocity", velocityPercentage)]
        errors = self.__findErrors(
            self.__checkRange("Radius", radiusInCm, low=0),
            self.__checkAbove("Wheelbase", self.WHEEL_BASE_IN_CENTIMETERS, 0),
            self.__checkDegrees(degrees),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        )
        if errors:
            self.__printErrors("Arc Turn", inputs, errors, callStartTime)
            return

        # Preserve the reference arc's calculation order when converting to integer steering.
        velocity = int(self.__percentageToUnits(velocityPercentage))
        halfWheelBase = self.WHEEL_BASE_IN_CENTIMETERS / 2.0
        innerWheelRadius = radiusInCm - halfWheelBase
        outerWheelRadius = radiusInCm + halfWheelBase
        wheelRadiusRatio = -1 if radiusInCm == 0 else innerWheelRadius / outerWheelRadius

        steering = int((1 - wheelRadiusRatio) * 50)
        if steering == 0:
            self.__printErrors("Arc Turn", inputs, ["Radius is too large for a nonzero steering command"], callStartTime)
            return
        if degrees < 0:
            steering = -steering

        await self.__resetYaw()
        try:
            motor_pair.move(motor_pair.PAIR_1, steering, velocity=velocity)
            await runloop.until(lambda: self.__turnCompleted(degrees))
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Arc Turn", inputs, [("Steering", steering), ("Actual Degrees Turned", self.__yaw())], callStartTime)

    async def proportionalTurn(self, degrees, turnType=None, velocityPercentage=None, timeout=None) -> None:
        turnType = self.DEFAULTS["TURN_TYPE"] if turnType is None else turnType
        if timeout is None:
            timeout = self.DEFAULTS["TURN_TIMEOUT"]
        if velocityPercentage is None and turnType in self.PROPORTIONAL_TURN_TYPES:
            velocityPercentage = self.PROPORTIONAL_TURN[turnType]["VELOCITY"]
        callStartTime = time.ticks_ms()
        inputs = [
            ("Type", turnType),
            ("Degrees", degrees),
            ("Velocity", velocityPercentage),
            ("Timeout", timeout),
        ]
        errors = self.__findErrors(
            self.__checkOneOf("Turn type", turnType, self.PROPORTIONAL_TURN_TYPES),
            self.__checkDegrees(degrees),
            self.__checkVelocity(velocityPercentage),
            self.__checkAbove("Timeout", timeout, 0),
        )
        if errors:
            self.__printErrors("Proportional Turn", inputs, errors, callStartTime)
            return
        settings = self.PROPORTIONAL_TURN[turnType]

        await self.__resetYaw()
        minTurnPower = self.WHEEL_MAX_VELOCITY * settings["MIN"]
        maxTurnPower = self.WHEEL_MAX_VELOCITY * settings["MAX"]
        turnStartTime = time.ticks_ms()
        result = "Timed Out"

        try:
            while time.ticks_diff(time.ticks_ms(), turnStartTime) < timeout * 1000:
                if degrees > 0:
                    turnError = degrees - self.__yaw()
                else:
                    turnError = self.__yaw() - degrees

                turnPower = turnError * velocityPercentage/100 * self.WHEEL_MAX_VELOCITY/settings["DIVISOR"]

                turnPower = max(minTurnPower, min(maxTurnPower, turnPower))
                self.__turnWheels(degrees, turnType, int(turnPower))

                if self.__turnCompleted(degrees):
                    result = "Completed"
                    break
                await runloop.sleep_ms(0)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Proportional Turn", inputs, [("Result", result), ("Actual Degrees Turned", self.__yaw())], callStartTime)

    async def moveForward(self, rotations, velocityPercentage=None, acceleration=None, deceleration=None) -> None:
        velocityPercentage = self.DEFAULTS["GENERAL_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        deceleration = self.DECELERATION if deceleration is None else deceleration
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, rotations),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Deceleration (cm/s^2)", deceleration),
        ]
        errors = self.__findErrors(
            self.__checkNotZero(distanceLabel, rotations),
            self.__checkVelocity(velocityPercentage),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        motorDeceleration = self.__motorAcceleration("Deceleration", deceleration, errors)
        if errors:
            self.__printErrors("Move Forward", inputs, errors, callStartTime)
            return

        rotations = self.__toRotations(rotations)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        startPosition = motor.relative_position(rightPort) if self.DEBUG else 0
        try:
            status = await motor_pair.move_for_degrees(
                motor_pair.PAIR_1, int(rotations * self.DEGREES_PER_ROTATION), 0,
                velocity=int(self.__percentageToUnits(velocityPercentage)), stop=motor.BRAKE,
                acceleration=motorAcceleration, deceleration=motorDeceleration,
            )
        except BaseException:
            motor_pair.stop(motor_pair.PAIR_1)
            raise
        self.__checkDriveStatus(status)
        if self.DEBUG:
            travel = self.__travelResult(motor.relative_position(rightPort) - startPosition)
            self.__printResults("Move Forward", inputs, [travel], callStartTime)

    async def moveStraightGyro(self, rotations, velocityPercentage=None, acceleration=None, brakeStartPercentage=None, correctionMultiplier=None) -> None:
        velocityPercentage = self.DEFAULTS["GENERAL_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        brakeStartPercentage = self.BRAKE_START_PERCENTAGE if brakeStartPercentage is None else brakeStartPercentage
        correctionMultiplier = self.CORRECTION_MULTIPLIER if correctionMultiplier is None else correctionMultiplier
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, rotations),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Brake Start", brakeStartPercentage),
            ("Correction Multiplier", correctionMultiplier),
        ]
        errors = self.__findErrors(
            self.__checkNotZero(distanceLabel, rotations),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
            self.__checkRange("Brake start", brakeStartPercentage, 0, 1),
            self.__checkBelow("Correction multiplier", correctionMultiplier, 0),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("Move Straight (Gyro)", inputs, errors, callStartTime)
            return

        rotations = self.__toRotations(rotations)
        motion_sensor.reset_yaw(0)

        direction = 1 if rotations > 0 else -1
        velocity = int(self.__percentageToUnits(abs(velocityPercentage)) * direction)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        degrees = rotations * self.DEGREES_PER_ROTATION
        motor.reset_relative_position(rightPort, 0)
        brakeStartDistance = degrees * brakeStartPercentage
        endSpeed = min(abs(velocity), self.WHEEL_MAX_VELOCITY * self.END_SPEED_PERCENTAGE)

        try:
            while direction * motor.relative_position(rightPort) < direction * degrees:
                correction = self.__gyroCorrection(correctionMultiplier)
                speedReduction = 0
                degreesTraveled = motor.relative_position(rightPort)
                if direction * degreesTraveled > direction * brakeStartDistance:
                    speedReduction = direction * min(abs(velocity) * degreesTraveled/degrees, abs(velocity) - endSpeed)
                self.__driveCorrected(velocity - int(speedReduction), correction, motorAcceleration)
                await runloop.sleep_ms(0)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Move Straight (Gyro)", inputs, [self.__travelResult(motor.relative_position(rightPort)), ("Ending Drift", self.__yaw())], callStartTime)

    async def squareUpOnWall(self, seconds=None, velocityPercentage=None, acceleration=None, deceleration=None) -> None:
        seconds = self.DEFAULTS["WALL_SECONDS"] if seconds is None else seconds
        velocityPercentage = self.DEFAULTS["WALL_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.DEFAULTS["WALL_ACCELERATION"] if acceleration is None else acceleration
        deceleration = self.DEFAULTS["WALL_DECELERATION"] if deceleration is None else deceleration
        callStartTime = time.ticks_ms()
        inputs = [
            ("Seconds", seconds),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Deceleration (cm/s^2)", deceleration),
        ]
        errors = self.__findErrors(
            self.__checkAbove("Seconds", seconds, 0),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        motorDeceleration = self.__motorAcceleration("Deceleration", deceleration, errors)
        if errors:
            self.__printErrors("Square Up On Wall", inputs, errors, callStartTime)
            return

        wallStartTime = time.ticks_ms()
        try:
            status = await motor_pair.move_for_time(
                motor_pair.PAIR_1, int(seconds * 1000), 0, velocity=int(self.__percentageToUnits(velocityPercentage)),
                stop=motor.BRAKE, acceleration=motorAcceleration, deceleration=motorDeceleration,
            )
        except BaseException:
            motor_pair.stop(motor_pair.PAIR_1)
            raise
        self.__checkDriveStatus(status)
        if self.DEBUG:
            self.__printResults("Square Up On Wall", inputs, [("Actual Seconds", time.ticks_diff(time.ticks_ms(), wallStartTime) / 1000)], callStartTime)

    async def moveStraightUntilLine(self, lineColor, bothSensorsOnLine=False, velocityPercentage=None, acceleration=None,
                                    leftLightSensorPort=None, rightLightSensorPort=None) -> int:
        leftPort, rightPort = self.__sensorPorts(leftLightSensorPort, rightLightSensorPort)
        velocityPercentage = self.DEFAULTS["LINE_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        callStartTime = time.ticks_ms()
        inputs = [
            ("Line Color", self.__colorName(lineColor)),
            ("Wait For Both Sensors", bothSensorsOnLine),
            ("Left Sensor", self.__portName(leftPort)),
            ("Right Sensor", self.__portName(rightPort)),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
        ]

        errors = self.__findErrors(
            self.__checkOneOf("Line color", lineColor, self.LINE_COLOR_NAMES),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("Move Straight Until Line", inputs, errors, callStartTime)
            return -1

        triggeredSensorPort = None

        def foundLine():
            nonlocal triggeredSensorPort
            triggeredSensorPort = self.__lineTrigger(leftPort, rightPort, lineColor, bothSensorsOnLine)
            return triggeredSensorPort is not None

        try:
            motor_pair.move(motor_pair.PAIR_1, 0, velocity=int(self.__percentageToUnits(velocityPercentage)), acceleration=motorAcceleration)
            await runloop.until(foundLine)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Move Straight Until Line", inputs, [("Triggered Sensor", self.__portName(triggeredSensorPort))] + self.__sensorReadings(leftPort, rightPort), callStartTime)
        return triggeredSensorPort

    async def moveStraightUntilLineGyro(self, lineColor, bothSensorsOnLine=False, velocityPercentage=None, acceleration=None, correctionMultiplier=None,
                                        leftLightSensorPort=None, rightLightSensorPort=None) -> int:
        leftPort, rightPort = self.__sensorPorts(leftLightSensorPort, rightLightSensorPort)
        velocityPercentage = self.DEFAULTS["LINE_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        correctionMultiplier = self.CORRECTION_MULTIPLIER if correctionMultiplier is None else correctionMultiplier
        callStartTime = time.ticks_ms()
        inputs = [
            ("Line Color", self.__colorName(lineColor)),
            ("Wait For Both Sensors", bothSensorsOnLine),
            ("Left Sensor", self.__portName(leftPort)),
            ("Right Sensor", self.__portName(rightPort)),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Correction Multiplier", correctionMultiplier),
        ]
        errors = self.__findErrors(
            self.__checkOneOf("Line color", lineColor, self.LINE_COLOR_NAMES),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
            self.__checkBelow("Correction multiplier", correctionMultiplier, 0),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("Move Straight Until Line (Gyro)", inputs, errors, callStartTime)
            return -1

        await self.__resetYaw()
        motorPort = self.PORTS["RIGHT_MOTOR"]
        motor.reset_relative_position(motorPort, 0)
        velocity = int(self.__percentageToUnits(velocityPercentage))

        try:
            while True:
                triggeredSensorPort = self.__lineTrigger(leftPort, rightPort, lineColor, bothSensorsOnLine)
                if triggeredSensorPort is not None:
                    break
                correction = self.__gyroCorrection(correctionMultiplier)
                self.__driveCorrected(velocity, correction, motorAcceleration)
                await runloop.sleep_ms(self.LOOP_DELAY_MS)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Move Straight Until Line (Gyro)", inputs, [("Triggered Sensor", self.__portName(triggeredSensorPort))] + self.__sensorReadings(leftPort, rightPort) +
                             [self.__travelResult(motor.relative_position(motorPort)), ("Ending Drift", self.__yaw())], callStartTime)
        return triggeredSensorPort

    async def getSecondLightSensorOnLine(self, lineColor, velocityPercentage=None, acceleration=None,
                                         leftLightSensorPort=None, rightLightSensorPort=None) -> None:
        """Hold the wheel already on the line and pivot the other sensor onto it."""
        leftPort, rightPort = self.__sensorPorts(leftLightSensorPort, rightLightSensorPort)
        velocityPercentage = self.DEFAULTS["LINE_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        callStartTime = time.ticks_ms()
        inputs = [("Line Color", self.__colorName(lineColor)), ("Velocity", velocityPercentage),
                  ("Left Sensor", self.__portName(leftPort)), ("Right Sensor", self.__portName(rightPort)),
                  ("Acceleration (cm/s^2)", acceleration)]
        errors = self.__findErrors(
            self.__checkOneOf("Line color", lineColor, self.LINE_COLOR_NAMES),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("Get Second Light Sensor On Line", inputs, errors, callStartTime)
            return

        velocity = int(self.__percentageToUnits(velocityPercentage))
        try:
            if self.__onLine(leftPort, lineColor):
                movingSensor = rightPort
                motor_pair.move_tank(motor_pair.PAIR_1, 0, velocity, acceleration=motorAcceleration)
            else:
                movingSensor = leftPort
                motor_pair.move_tank(motor_pair.PAIR_1, velocity, 0, acceleration=motorAcceleration)
            await runloop.until(lambda: self.__onLine(movingSensor, lineColor))
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("Get Second Light Sensor On Line", inputs, self.__sensorReadings(leftPort, rightPort), callStartTime)

    async def squareUpOnLine(self, lineColor, velocityPercentage=None, acceleration=None,
                             leftLightSensorPort=None, rightLightSensorPort=None) -> None:
        leftPort, rightPort = self.__sensorPorts(leftLightSensorPort, rightLightSensorPort)
        velocityPercentage = self.DEFAULTS["SQUARE_UP_LINE_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        callStartTime = time.ticks_ms()
        inputs = [
            ("Line Color", self.__colorName(lineColor)),
            ("Left Sensor", self.__portName(leftPort)),
            ("Right Sensor", self.__portName(rightPort)),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
        ]

        errors = self.__findErrors(
            self.__checkOneOf("Line color", lineColor, self.LINE_COLOR_NAMES),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("Square Up On Line", inputs, errors, callStartTime)
            return

        velocity = self.__percentageToUnits(velocityPercentage)
        leftMotor, rightMotor = self.PORTS["LEFT_MOTOR"], self.PORTS["RIGHT_MOTOR"]
        try:
            motor.run(leftMotor, int(-velocity), acceleration=motorAcceleration)
            motor.run(rightMotor, int(velocity), acceleration=motorAcceleration)
            leftSensorFoundLine = False
            rightSensorFoundLine = False
            while not leftSensorFoundLine or not rightSensorFoundLine:
                if not leftSensorFoundLine and self.__onLine(leftPort, lineColor):
                    motor.stop(leftMotor)
                    leftSensorFoundLine = True
                if not rightSensorFoundLine and self.__onLine(rightPort, lineColor):
                    motor.stop(rightMotor)
                    rightSensorFoundLine = True
                if not (leftSensorFoundLine and rightSensorFoundLine):
                    await runloop.sleep_ms(0)
        except BaseException:
            try:
                motor.stop(leftMotor)
            finally:
                motor.stop(rightMotor)
            raise

        if self.DEBUG:
            self.__printResults("Square Up On Line", inputs, self.__sensorReadings(leftPort, rightPort), callStartTime)

    async def pidBlackLineFollow(self, rotations, sensorPort, midPointReflectionPercentage, edgeToFollow, proportionalCoef=None, integralCoef=None, derivativeCoef=None, velocityPercentage=None, acceleration=None) -> None:
        proportionalCoef = self.DEFAULTS["PID_P"] if proportionalCoef is None else proportionalCoef
        integralCoef = self.DEFAULTS["PID_I"] if integralCoef is None else integralCoef
        derivativeCoef = self.DEFAULTS["PID_D"] if derivativeCoef is None else derivativeCoef
        velocityPercentage = self.DEFAULTS["PID_VELOCITY"] if velocityPercentage is None else velocityPercentage
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, rotations),
            ("Sensor", self.__portName(sensorPort)),
            ("Midpoint Reflection", midPointReflectionPercentage),
            ("Edge", edgeToFollow),
            ("P", proportionalCoef),
            ("I", integralCoef),
            ("D", derivativeCoef),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
        ]
        errors = self.__findErrors(
            self.__checkNotZero(distanceLabel, rotations),
            self.__checkVelocity(velocityPercentage),
            self.__checkRange("P", proportionalCoef),
            self.__checkRange("I", integralCoef),
            self.__checkRange("D", derivativeCoef),
            self.__checkRange("Midpoint reflection", midPointReflectionPercentage, 0, 100),
            self.__checkOneOf("Edge", edgeToFollow, (self.BLACK_LINE_LEFT_EDGE, self.BLACK_LINE_RIGHT_EDGE)),
        )
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, errors)
        if errors:
            self.__printErrors("PID Black Line Follow", inputs, errors, callStartTime)
            return

        rotations = self.__toRotations(rotations)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        direction = 1 if rotations > 0 else -1
        velocity = self.__percentageToUnits(velocityPercentage) * direction
        degreesToMove = rotations * self.DEGREES_PER_ROTATION
        motor.reset_relative_position(rightPort, 0)

        lastError = 0.0
        integral = 0.0

        try:
            while direction * motor.relative_position(rightPort) < abs(degreesToMove):
                error = midPointReflectionPercentage - color_sensor.reflection(sensorPort)
                integral = max(-self.INTEGRAL_LIMIT, min(self.INTEGRAL_LIMIT, integral + error))
                derivative = error - lastError
                lastError = error

                turnCorrectionPercentage = proportionalCoef * error + integralCoef * integral + derivativeCoef * derivative
                turnCorrectionAmount = self.__percentageToUnits(turnCorrectionPercentage) * direction

                if edgeToFollow == self.BLACK_LINE_LEFT_EDGE:
                    turnCorrectionAmount = -turnCorrectionAmount
                self.__driveCorrected(velocity, turnCorrectionAmount, motorAcceleration)
                await runloop.sleep_ms(self.PID_LOOP_DELAY_MS)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printResults("PID Black Line Follow", inputs, [self.__travelResult(motor.relative_position(rightPort)), ("Final Sensor Reflection", color_sensor.reflection(sensorPort))], callStartTime)

    async def thatWasEasy(self, missionNumber=None):
        if not self.DEBUG:
            return
        for frequency, duration in self.RANDOM:
            await sound.beep(frequency, duration, self.RANDOM_OTHER, waveform=sound.WAVEFORM_SQUARE)
        print("That was easy!")
        if missionNumber is not None:
            print("Mission " + str(missionNumber) + " was a piece of cake.")
        print("")


async def selectMission(robot, missions, colors, calibrate=False):
    """Select a mission with the arrows and start it with the Bluetooth button."""
    alphabet = "ABCDEFGHIJKLMN"
    selected = 0
    reflectionSlot = -2 if calibrate else -1

    def setButtonColors():
        buttonColor = colors[selected % len(colors)]
        hub.light.color(0, buttonColor)
        hub.light.color(1, buttonColor)

    setButtonColors()
    light_matrix.write(alphabet[selected])
    while True:
        if hub.button.pressed(hub.button.RIGHT):
            step, frequency = 1, 85
        elif hub.button.pressed(hub.button.LEFT):
            step, frequency = -1, 300
        elif hub.button.pressed(3):  # Bluetooth button
            if 0 <= selected < len(missions):
                print("Running mission " + str(selected) + ".")
                mission = missions[selected]
                if mission is not None:
                    await mission(robot)
            elif selected == reflectionSlot:
                print("Checking right light sensor reflection.")
                light_matrix.write(str(robot.readReflection()), 100, 700)
                print("Black light reflection is: ", robot.LIGHT_REFLECTIONS["BLACK"])
            elif calibrate and selected == -1:
                print("Calibrating black reflection on right light sensor.")
                threshold = robot.calibrateBlackLine()
                print("Black light reflection is: ", threshold)
                light_matrix.write(str(threshold))
                sound.beep(freq=1000, volume=100, duration=250)
            continue
        else:
            await runloop.sleep_ms(robot.LOOP_DELAY_MS)
            continue

        await runloop.sleep_ms(250)
        selected += step
        light_matrix.write(alphabet[selected % len(alphabet)])
        setButtonColors()
        sound.beep(freq=frequency, volume=100, duration=250)
''')

readDirectory()
