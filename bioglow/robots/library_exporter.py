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

ROCKSTAR_SOURCE = r'''import time
from math import isfinite

import color
import color_sensor
import hub
import motor
import motor_pair
import runloop
from hub import light_matrix, motion_sensor, port, sound


class LineTimeoutError(RuntimeError):
    pass


def _showFault(stopMotors=False):
    if stopMotors:
        for motorPort in (port.A, port.B, port.C, port.D, port.E, port.F):
            try:
                motor.stop(motorPort)
            except (OSError, ValueError, RuntimeError):
                pass
    hub.light.color(0, color.RED)
    hub.light.color(1, color.RED)
    light_matrix.write("X")


async def runProgram(program):
    try:
        await program()
    except Exception:
        _showFault(stopMotors=True)
        raise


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
    MAX_MOTOR_ACCELERATION = 10000
    MAX_TURN_DEGREES = 179

    TURN_TYPES = ("PIVOT", "SPIN")
    PROPORTIONAL_TURN_TYPES = TURN_TYPES
    PROPORTIONAL_TURN = {
        "PIVOT": {"MIN": 0.15, "MAX": 0.40, "DIVISOR": 40, "VELOCITY": 40},
        "SPIN": {"MIN": 0.10, "MAX": 0.35, "DIVISOR": 60, "VELOCITY": 30},
    }

    DEFAULTS = {
        "ARC_VELOCITY": 20,
        "TURN_TIMEOUT": 2.0,
        "LINE_TIMEOUT": 10.0,
        "SQUARE_UP_LINE_TIMEOUT": 5.0,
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

    def __init__(
        self,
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
    ):
        self.ROBOT_NAME = robot
        self.PORTS = {
            "LEFT_MOTOR": leftMotorPort,
            "RIGHT_MOTOR": rightMotorPort,
            "LEFT_SENSOR": leftSensorPort,
            "RIGHT_SENSOR": rightSensorPort,
        }
        for name, value in self.PORTS.items():
            self.__requirePort(name, value)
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
        if sensorPort is None:
            sensorPort = self.PORTS["RIGHT_SENSOR"]
        return color_sensor.reflection(self.__requirePort("sensorPort", sensorPort))

    def calibrateBlackLine(self, sensorPort=None):
        threshold = self.readReflection(sensorPort) + 5
        self.LIGHT_REFLECTIONS["BLACK"] = threshold
        return threshold

    def __default(self, key, value):
        return self.DEFAULTS[key] if value is None else value

    def __requirePort(self, name, value):
        if type(value) is not int or not 0 <= value < len(self.PORT_NAMES):
            _showFault()
            raise ValueError(name + " must be a hub port A-F, got " + str(value))
        return value

    def __portName(self, portNumber):
        if 0 <= portNumber < len(self.PORT_NAMES):
            return "Port " + self.PORT_NAMES[portNumber]
        return str(portNumber)

    def __printReport(self, functionName, inputs, results, startTime):
        print("[" + self.ROBOT_NAME + "] " + functionName)
        for fields in (inputs, results):
            for name, value in fields:
                if isinstance(value, float) and isfinite(value):
                    value = round(value, 2)
                print("[" + name + "] " + str(value))
        elapsed = time.ticks_diff(time.ticks_ms(), startTime) / 1000
        print("[Time] " + "{:.2f}".format(elapsed))
        print()

    def __validateInputs(self, functionName, inputs, checks, startTime):
        errors = [message for message in checks if message]
        if not errors:
            return
        self.__printReport(functionName, inputs, [("Error", message) for message in errors], startTime)
        _showFault()
        raise ValueError(functionName + ": " + ", ".join(errors))

    def __isNumber(self, value) -> bool:
        if isinstance(value, float):
            return isfinite(value)
        return isinstance(value, int) and not isinstance(value, bool)

    def __checkRange(self, name, value, low=None, high=None, nonzero=False, maxMagnitude=None):
        if maxMagnitude is not None:
            low, high = -maxMagnitude, maxMagnitude
        if self.__isNumber(value):
            inRange = (low is None or value >= low) and (high is None or value <= high)
            if inRange and (not nonzero or value != 0):
                return None
        elif not nonzero:
            return name + " must be a finite number, got " + str(value)

        if nonzero and low == 0 and high is None:
            limit = "more than 0"
        elif nonzero and high == 0 and low is None:
            limit = "less than 0"
        else:
            if low is None and high is None:
                limit = "a number"
            elif high is None:
                limit = str(low) + " or more"
            elif low is None:
                limit = str(high) + " or less"
            else:
                limit = str(low) + " to " + str(high)
            if nonzero:
                limit += " and not 0"
        return name + " must be " + limit + ", got " + str(value)

    def __checkOneOf(self, name, value, allowed):
        choices = tuple(allowed) if isinstance(allowed, dict) else allowed
        if value not in choices:
            names = list(allowed.values()) if isinstance(allowed, dict) else list(allowed)
            return name + " must be " + " or ".join(str(n) for n in names) + ", got " + str(value)

    def __checkVelocity(self, velocityPercentage, allowNegative=False):
        if allowNegative:
            error = self.__checkRange(
                "Velocity", velocityPercentage, nonzero=True, maxMagnitude=self.MAX_VELOCITY_PERCENTAGE
            )
            if error:
                return error
            if abs(self.__motorSpeed(velocityPercentage)) < 1:
                return "Velocity must produce at least 1 degree per second, got " + str(velocityPercentage)
            return None
        return self.__checkRange("Velocity", velocityPercentage, 1, self.MAX_VELOCITY_PERCENTAGE)

    def __motorAcceleration(self, name, value, errors):
        circumference = self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS
        if not self.__isNumber(circumference) or circumference <= 0:
            errors.append(
                "Wheel circumference must be a positive finite number in cm, got " + str(circumference)
            )
            return None
        if not self.__isNumber(value) or value <= 0:
            errors.append(name + " must be a positive finite number in cm/s^2, got " + str(value))
            return None

        try:
            motorRate = value / circumference * self.DEGREES_PER_ROTATION
        except OverflowError:
            motorRate = float("inf")
        if 0.5 <= motorRate < self.MAX_MOTOR_ACCELERATION + 0.5:
            return int(motorRate + 0.5)
        cmPerDegree = circumference / self.DEGREES_PER_ROTATION
        if motorRate < 0.5:
            errors.append(
                name
                + " "
                + str(value)
                + " is too small to move this wheel. Use "
                + str(cmPerDegree)
                + " cm/s^2 for the lowest motor setting."
            )
        else:
            errors.append(
                name
                + " "
                + str(value)
                + " exceeds the motor limit for this wheel. Use "
                + str(self.MAX_MOTOR_ACCELERATION * cmPerDegree)
                + " cm/s^2 for the highest setting."
            )
        return None

    def __targetDegrees(self, distance):
        rotations = distance
        if self.CENTIMETERS:
            rotations = distance / self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS
            rotations = round(rotations, 6) or rotations
        return rotations * self.DEGREES_PER_ROTATION

    def __travelResult(self, degrees):
        rotations = degrees / self.DEGREES_PER_ROTATION
        if self.CENTIMETERS:
            return ("Actual Distance Traveled (cm)", rotations * self.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS)
        return ("Actual Rotations Traveled", rotations)

    def __motorSpeed(self, percentage):
        return self.WHEEL_MAX_VELOCITY * percentage / 100

    def __yaw(self):
        return motion_sensor.tilt_angles()[0] * self.YAW_SCALE

    def __gyroCorrection(self, multiplier):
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

    async def __turnUntilAngle(self, degrees, startTurn):
        await self.__resetYaw()
        try:
            startTurn()
            await runloop.until(lambda: abs(self.__yaw()) >= abs(degrees))
        finally:
            motor_pair.stop(motor_pair.PAIR_1)

    def __turnWheels(self, degrees, turnType, velocity):
        inner = -velocity if turnType == "SPIN" else 0
        left, right = (velocity, inner) if degrees > 0 else (inner, velocity)
        motor_pair.move_tank(motor_pair.PAIR_1, left, right)

    async def __runDrive(self, move, amount, velocityPercentage, acceleration, deceleration):
        try:
            status = await move(
                motor_pair.PAIR_1, int(amount), 0,
                velocity=int(self.__motorSpeed(velocityPercentage)), stop=motor.BRAKE,
                acceleration=acceleration, deceleration=deceleration,
            )
        except BaseException:
            motor_pair.stop(motor_pair.PAIR_1)
            raise
        if status == motor.CANCELED:
            raise RuntimeError("Drive movement was canceled")
        if status in (motor.ERROR, motor.DISCONNECTED):
            motor_pair.stop(motor_pair.PAIR_1)
            raise OSError("Drive motor error or disconnection (status " + str(status) + ")")

    def __lineSettings(self, leftPort, rightPort, velocity, acceleration, velocityDefault="LINE_VELOCITY"):
        leftPort = (
            self.PORTS["LEFT_SENSOR"] if leftPort is None else self.__requirePort("leftLightSensorPort", leftPort)
        )
        rightPort = (
            self.PORTS["RIGHT_SENSOR"] if rightPort is None else self.__requirePort("rightLightSensorPort", rightPort)
        )
        velocity = self.__default(velocityDefault, velocity)
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        return (leftPort, rightPort), velocity, acceleration

    def __onLine(self, sensorPort, lineColor) -> bool:
        if lineColor == color.BLACK:
            return color_sensor.reflection(sensorPort) < self.LIGHT_REFLECTIONS["BLACK"]
        return color_sensor.reflection(sensorPort) > self.LIGHT_REFLECTIONS["WHITE"]

    def __lineTrigger(self, sensorPorts, lineColor, bothSensorsOnLine):
        leftPort, rightPort = sensorPorts
        if self.__onLine(leftPort, lineColor):
            if not bothSensorsOnLine or self.__onLine(rightPort, lineColor):
                return leftPort
        elif not bothSensorsOnLine and self.__onLine(rightPort, lineColor):
            return rightPort
        return None

    def __lineInputs(self, lineColor, sensorPorts, velocity, acceleration, extraCheck=None):
        leftPort, rightPort = sensorPorts
        inputs = [
            (
                "Line Color",
                self.LINE_COLOR_NAMES[lineColor]
                if lineColor in tuple(self.LINE_COLOR_NAMES)
                else "Invalid (" + str(lineColor) + ")",
            ),
            ("Left Sensor", self.__portName(leftPort)),
            ("Right Sensor", self.__portName(rightPort)),
            ("Velocity", velocity),
            ("Acceleration (cm/s^2)", acceleration),
        ]
        checks = [
            self.__checkOneOf("Line color", lineColor, self.LINE_COLOR_NAMES),
            self.__checkVelocity(velocity, allowNegative=True),
            extraCheck,
        ]
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, checks)
        return inputs, checks, motorAcceleration

    def __sensorReadings(self, sensorPorts):
        leftPort, rightPort = sensorPorts
        return [
            ("Left Sensor Reflection", color_sensor.reflection(leftPort)),
            ("Right Sensor Reflection", color_sensor.reflection(rightPort)),
        ]

    async def turn(self, degrees, velocityPercentage=None, turnType=None) -> None:
        turnType = self.__default("TURN_TYPE", turnType)
        velocityPercentage = self.__default("GENERAL_VELOCITY", velocityPercentage)
        callStartTime = time.ticks_ms()
        inputs = [("Type", turnType), ("Degrees", degrees), ("Velocity", velocityPercentage)]
        speedMagnitude = (
            abs(velocityPercentage) if self.__isNumber(velocityPercentage) else velocityPercentage
        )
        checks = [
            self.__checkOneOf("Turn type", turnType, self.TURN_TYPES),
            self.__checkRange("Degrees", degrees, nonzero=True, maxMagnitude=self.MAX_TURN_DEGREES),
            self.__checkRange("Velocity magnitude", speedMagnitude, 1, self.MAX_VELOCITY_PERCENTAGE),
        ]
        self.__validateInputs("Turn", inputs, checks, callStartTime)
        velocity = int(self.__motorSpeed(velocityPercentage))

        await self.__turnUntilAngle(degrees, lambda: self.__turnWheels(degrees, turnType, velocity))
        if self.DEBUG:
            self.__printReport("Turn", inputs, [("Actual Degrees Turned", self.__yaw())], callStartTime)

    async def arcTurn(self, radiusInCm, degrees, velocityPercentage=None) -> None:
        velocityPercentage = self.__default("ARC_VELOCITY", velocityPercentage)
        callStartTime = time.ticks_ms()
        inputs = [("Radius", radiusInCm), ("Degrees", degrees), ("Velocity", velocityPercentage)]
        checks = [
            self.__checkRange("Radius", radiusInCm, low=0),
            self.__checkRange("Wheelbase", self.WHEEL_BASE_IN_CENTIMETERS, low=0, nonzero=True),
            self.__checkRange("Degrees", degrees, nonzero=True, maxMagnitude=self.MAX_TURN_DEGREES),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        ]
        self.__validateInputs("Arc Turn", inputs, checks, callStartTime)

        velocity = int(self.__motorSpeed(velocityPercentage))
        halfWheelBase = self.WHEEL_BASE_IN_CENTIMETERS / 2.0
        innerWheelRadius = radiusInCm - halfWheelBase
        outerWheelRadius = radiusInCm + halfWheelBase
        wheelRadiusRatio = -1 if radiusInCm == 0 else innerWheelRadius / outerWheelRadius

        steering = int((1 - wheelRadiusRatio) * 50)
        if steering == 0:
            self.__validateInputs(
                "Arc Turn",
                inputs,
                ["Radius is too large for a nonzero steering command, got " + str(radiusInCm)],
                callStartTime,
            )
        if degrees < 0:
            steering = -steering

        await self.__turnUntilAngle(
            degrees, lambda: motor_pair.move(motor_pair.PAIR_1, steering, velocity=velocity)
        )
        if self.DEBUG:
            self.__printReport(
                "Arc Turn",
                inputs,
                [("Steering", steering), ("Actual Degrees Turned", self.__yaw())],
                callStartTime,
            )

    async def proportionalTurn(self, degrees, velocityPercentage=None, turnType=None, timeout=None) -> None:
        turnType = self.__default("TURN_TYPE", turnType)
        timeout = self.__default("TURN_TIMEOUT", timeout)
        if velocityPercentage is None and turnType in self.PROPORTIONAL_TURN_TYPES:
            velocityPercentage = self.PROPORTIONAL_TURN[turnType]["VELOCITY"]
        callStartTime = time.ticks_ms()
        inputs = [
            ("Type", turnType),
            ("Degrees", degrees),
            ("Velocity", velocityPercentage),
            ("Timeout", timeout),
        ]
        checks = [
            self.__checkOneOf("Turn type", turnType, self.PROPORTIONAL_TURN_TYPES),
            self.__checkRange("Degrees", degrees, nonzero=True, maxMagnitude=self.MAX_TURN_DEGREES),
            self.__checkVelocity(velocityPercentage),
            self.__checkRange("Timeout", timeout, low=0, nonzero=True),
        ]
        self.__validateInputs("Proportional Turn", inputs, checks, callStartTime)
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

                turnPower = (
                    turnError * velocityPercentage / 100 * self.WHEEL_MAX_VELOCITY / settings["DIVISOR"]
                )

                turnPower = max(minTurnPower, min(maxTurnPower, turnPower))
                self.__turnWheels(degrees, turnType, int(turnPower))

                if abs(self.__yaw()) >= abs(degrees):
                    result = "Completed"
                    break
                await runloop.sleep_ms(0)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printReport(
                "Proportional Turn",
                inputs,
                [("Result", result), ("Actual Degrees Turned", self.__yaw())],
                callStartTime,
            )

    async def moveForward(
        self, distance, velocityPercentage=None, acceleration=None, deceleration=None
    ) -> None:
        velocityPercentage = self.__default("GENERAL_VELOCITY", velocityPercentage)
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        deceleration = self.DECELERATION if deceleration is None else deceleration
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, distance),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Deceleration (cm/s^2)", deceleration),
        ]
        checks = [
            self.__checkRange(distanceLabel, distance, nonzero=True),
            self.__checkVelocity(velocityPercentage),
        ]
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, checks)
        motorDeceleration = self.__motorAcceleration("Deceleration", deceleration, checks)
        self.__validateInputs("Move Forward", inputs, checks, callStartTime)

        degrees = self.__targetDegrees(distance)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        startPosition = motor.relative_position(rightPort) if self.DEBUG else 0
        await self.__runDrive(
            motor_pair.move_for_degrees, degrees, velocityPercentage, motorAcceleration, motorDeceleration
        )
        if self.DEBUG:
            travel = self.__travelResult(motor.relative_position(rightPort) - startPosition)
            self.__printReport("Move Forward", inputs, [travel], callStartTime)

    async def moveStraightGyro(
        self,
        distance,
        velocityPercentage=None,
        acceleration=None,
        brakeStartPercentage=None,
        correctionMultiplier=None,
    ) -> None:
        velocityPercentage = self.__default("GENERAL_VELOCITY", velocityPercentage)
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        brakeStartPercentage = (
            self.BRAKE_START_PERCENTAGE if brakeStartPercentage is None else brakeStartPercentage
        )
        correctionMultiplier = (
            self.CORRECTION_MULTIPLIER if correctionMultiplier is None else correctionMultiplier
        )
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, distance),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Brake Start", brakeStartPercentage),
            ("Correction Multiplier", correctionMultiplier),
        ]
        checks = [
            self.__checkRange(distanceLabel, distance, nonzero=True),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
            self.__checkRange("Brake start", brakeStartPercentage, 0, 1),
            self.__checkRange("Correction multiplier", correctionMultiplier, high=0, nonzero=True),
        ]
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, checks)
        self.__validateInputs("Move Straight (Gyro)", inputs, checks, callStartTime)

        degrees = self.__targetDegrees(distance)
        motion_sensor.reset_yaw(0)

        direction = 1 if degrees > 0 else -1
        velocity = int(self.__motorSpeed(abs(velocityPercentage)) * direction)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        motor.reset_relative_position(rightPort, 0)
        brakeStartDistance = degrees * brakeStartPercentage
        endSpeed = min(abs(velocity), self.WHEEL_MAX_VELOCITY * self.END_SPEED_PERCENTAGE)

        try:
            while direction * motor.relative_position(rightPort) < direction * degrees:
                correction = self.__gyroCorrection(correctionMultiplier)
                speedReduction = 0
                degreesTraveled = motor.relative_position(rightPort)
                if direction * degreesTraveled > direction * brakeStartDistance:
                    speedReduction = direction * min(
                        abs(velocity) * degreesTraveled / degrees, abs(velocity) - endSpeed
                    )
                self.__driveCorrected(velocity - int(speedReduction), correction, motorAcceleration)
                await runloop.sleep_ms(0)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printReport(
                "Move Straight (Gyro)",
                inputs,
                [self.__travelResult(motor.relative_position(rightPort)), ("Ending Drift", self.__yaw())],
                callStartTime,
            )

    async def squareUpOnWall(
        self, seconds=None, velocityPercentage=None, acceleration=None, deceleration=None
    ) -> None:
        seconds = self.__default("WALL_SECONDS", seconds)
        velocityPercentage = self.__default("WALL_VELOCITY", velocityPercentage)
        acceleration = self.__default("WALL_ACCELERATION", acceleration)
        deceleration = self.__default("WALL_DECELERATION", deceleration)
        callStartTime = time.ticks_ms()
        inputs = [
            ("Seconds", seconds),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
            ("Deceleration (cm/s^2)", deceleration),
        ]
        checks = [
            self.__checkRange("Seconds", seconds, low=0, nonzero=True),
            self.__checkVelocity(velocityPercentage, allowNegative=True),
        ]
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, checks)
        motorDeceleration = self.__motorAcceleration("Deceleration", deceleration, checks)
        self.__validateInputs("Square Up On Wall", inputs, checks, callStartTime)

        wallStartTime = time.ticks_ms()
        await self.__runDrive(
            motor_pair.move_for_time, seconds * 1000, velocityPercentage, motorAcceleration, motorDeceleration
        )
        if self.DEBUG:
            self.__printReport(
                "Square Up On Wall",
                inputs,
                [("Actual Seconds", time.ticks_diff(time.ticks_ms(), wallStartTime) / 1000)],
                callStartTime,
            )

    async def moveStraightUntilLine(
        self,
        lineColor,
        bothSensorsOnLine=False,
        velocityPercentage=None,
        acceleration=None,
        leftLightSensorPort=None,
        rightLightSensorPort=None,
        timeout=None,
    ) -> int:
        sensorPorts, velocityPercentage, acceleration = self.__lineSettings(
            leftLightSensorPort, rightLightSensorPort, velocityPercentage, acceleration
        )
        timeout = self.__default("LINE_TIMEOUT", timeout)
        callStartTime = time.ticks_ms()
        inputs, checks, motorAcceleration = self.__lineInputs(
            lineColor, sensorPorts, velocityPercentage, acceleration,
            self.__checkRange("Timeout", timeout, low=0, nonzero=True),
        )
        inputs.append(("Wait For Both Sensors", bothSensorsOnLine))
        inputs.append(("Timeout", timeout))
        self.__validateInputs("Move Straight Until Line", inputs, checks, callStartTime)

        triggeredSensorPort = None

        def foundLine():
            nonlocal triggeredSensorPort
            triggeredSensorPort = self.__lineTrigger(sensorPorts, lineColor, bothSensorsOnLine)
            return (
                triggeredSensorPort is not None
                or time.ticks_diff(time.ticks_ms(), callStartTime) >= timeout * 1000
            )

        try:
            motor_pair.move(
                motor_pair.PAIR_1,
                0,
                velocity=int(self.__motorSpeed(velocityPercentage)),
                acceleration=motorAcceleration,
            )
            await runloop.until(foundLine)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if triggeredSensorPort is None:
            raise LineTimeoutError("moveStraightUntilLine timed out")
        if self.DEBUG:
            self.__printReport(
                "Move Straight Until Line",
                inputs,
                [("Triggered Sensor", self.__portName(triggeredSensorPort))]
                + self.__sensorReadings(sensorPorts),
                callStartTime,
            )
        return triggeredSensorPort

    async def moveStraightUntilLineGyro(
        self,
        lineColor,
        bothSensorsOnLine=False,
        velocityPercentage=None,
        acceleration=None,
        correctionMultiplier=None,
        leftLightSensorPort=None,
        rightLightSensorPort=None,
    ) -> int:
        sensorPorts, velocityPercentage, acceleration = self.__lineSettings(
            leftLightSensorPort, rightLightSensorPort, velocityPercentage, acceleration
        )
        correctionMultiplier = (
            self.CORRECTION_MULTIPLIER if correctionMultiplier is None else correctionMultiplier
        )
        callStartTime = time.ticks_ms()
        inputs, checks, motorAcceleration = self.__lineInputs(
            lineColor, sensorPorts, velocityPercentage, acceleration,
            self.__checkRange("Correction multiplier", correctionMultiplier, high=0, nonzero=True),
        )
        inputs.append(("Wait For Both Sensors", bothSensorsOnLine))
        inputs.append(("Correction Multiplier", correctionMultiplier))
        self.__validateInputs("Move Straight Until Line (Gyro)", inputs, checks, callStartTime)

        await self.__resetYaw()
        motorPort = self.PORTS["RIGHT_MOTOR"]
        motor.reset_relative_position(motorPort, 0)
        velocity = int(self.__motorSpeed(velocityPercentage))

        try:
            while True:
                triggeredSensorPort = self.__lineTrigger(sensorPorts, lineColor, bothSensorsOnLine)
                if triggeredSensorPort is not None:
                    break
                correction = self.__gyroCorrection(correctionMultiplier)
                self.__driveCorrected(velocity, correction, motorAcceleration)
                await runloop.sleep_ms(self.LOOP_DELAY_MS)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printReport(
                "Move Straight Until Line (Gyro)",
                inputs,
                [("Triggered Sensor", self.__portName(triggeredSensorPort))]
                + self.__sensorReadings(sensorPorts)
                + [self.__travelResult(motor.relative_position(motorPort)), ("Ending Drift", self.__yaw())],
                callStartTime,
            )
        return triggeredSensorPort

    async def getSecondLightSensorOnLine(
        self,
        lineColor,
        velocityPercentage=None,
        acceleration=None,
        leftLightSensorPort=None,
        rightLightSensorPort=None,
    ) -> None:
        sensorPorts, velocityPercentage, acceleration = self.__lineSettings(
            leftLightSensorPort, rightLightSensorPort, velocityPercentage, acceleration
        )
        callStartTime = time.ticks_ms()
        inputs, checks, motorAcceleration = self.__lineInputs(
            lineColor, sensorPorts, velocityPercentage, acceleration
        )
        self.__validateInputs("Get Second Light Sensor On Line", inputs, checks, callStartTime)

        velocity = int(self.__motorSpeed(velocityPercentage))
        leftPort, rightPort = sensorPorts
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
            self.__printReport(
                "Get Second Light Sensor On Line",
                inputs,
                self.__sensorReadings(sensorPorts),
                callStartTime,
            )

    async def squareUpOnLine(
        self,
        lineColor,
        velocityPercentage=None,
        acceleration=None,
        leftLightSensorPort=None,
        rightLightSensorPort=None,
        timeout=None,
    ) -> None:
        sensorPorts, velocityPercentage, acceleration = self.__lineSettings(
            leftLightSensorPort, rightLightSensorPort, velocityPercentage, acceleration,
            velocityDefault="SQUARE_UP_LINE_VELOCITY",
        )
        timeout = self.__default("SQUARE_UP_LINE_TIMEOUT", timeout)
        callStartTime = time.ticks_ms()
        inputs, checks, motorAcceleration = self.__lineInputs(
            lineColor, sensorPorts, velocityPercentage, acceleration,
            self.__checkRange("Timeout", timeout, low=0, nonzero=True),
        )
        inputs.append(("Timeout", timeout))
        self.__validateInputs("Square Up On Line", inputs, checks, callStartTime)

        velocity = self.__motorSpeed(velocityPercentage)
        leftPort, rightPort = sensorPorts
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
                    if time.ticks_diff(time.ticks_ms(), callStartTime) >= timeout * 1000:
                        raise LineTimeoutError("squareUpOnLine timed out")
                    await runloop.sleep_ms(0)
        except BaseException:
            try:
                motor.stop(leftMotor)
            finally:
                motor.stop(rightMotor)
            raise

        if self.DEBUG:
            self.__printReport(
                "Square Up On Line", inputs, self.__sensorReadings(sensorPorts), callStartTime
            )

    async def pidBlackLineFollow(
        self,
        distance,
        sensorPort,
        midPointReflectionPercentage,
        edgeToFollow,
        proportionalCoef=None,
        integralCoef=None,
        derivativeCoef=None,
        velocityPercentage=None,
        acceleration=None,
    ) -> None:
        self.__requirePort("sensorPort", sensorPort)
        proportionalCoef = self.__default("PID_P", proportionalCoef)
        integralCoef = self.__default("PID_I", integralCoef)
        derivativeCoef = self.__default("PID_D", derivativeCoef)
        velocityPercentage = self.__default("PID_VELOCITY", velocityPercentage)
        acceleration = self.ACCELERATION if acceleration is None else acceleration
        distanceLabel = "Distance (cm)" if self.CENTIMETERS else "Rotations"
        callStartTime = time.ticks_ms()
        inputs = [
            (distanceLabel, distance),
            ("Sensor", self.__portName(sensorPort)),
            ("Midpoint Reflection", midPointReflectionPercentage),
            ("Edge", edgeToFollow),
            ("P", proportionalCoef),
            ("I", integralCoef),
            ("D", derivativeCoef),
            ("Velocity", velocityPercentage),
            ("Acceleration (cm/s^2)", acceleration),
        ]
        checks = [
            self.__checkRange(distanceLabel, distance, nonzero=True),
            self.__checkVelocity(velocityPercentage),
            self.__checkRange("P", proportionalCoef),
            self.__checkRange("I", integralCoef),
            self.__checkRange("D", derivativeCoef),
            self.__checkRange("Midpoint reflection", midPointReflectionPercentage, 0, 100),
            self.__checkOneOf("Edge", edgeToFollow, (self.BLACK_LINE_LEFT_EDGE, self.BLACK_LINE_RIGHT_EDGE)),
        ]
        motorAcceleration = self.__motorAcceleration("Acceleration", acceleration, checks)
        self.__validateInputs("PID Black Line Follow", inputs, checks, callStartTime)

        degrees = self.__targetDegrees(distance)
        rightPort = self.PORTS["RIGHT_MOTOR"]
        direction = 1 if degrees > 0 else -1
        velocity = self.__motorSpeed(velocityPercentage) * direction
        motor.reset_relative_position(rightPort, 0)

        lastError = 0.0
        integral = 0.0

        try:
            while direction * motor.relative_position(rightPort) < abs(degrees):
                error = midPointReflectionPercentage - color_sensor.reflection(sensorPort)
                integral = max(-self.INTEGRAL_LIMIT, min(self.INTEGRAL_LIMIT, integral + error))
                derivative = error - lastError
                lastError = error

                turnCorrectionPercentage = (
                    proportionalCoef * error + integralCoef * integral + derivativeCoef * derivative
                )
                turnCorrectionAmount = self.__motorSpeed(turnCorrectionPercentage) * direction

                if edgeToFollow == self.BLACK_LINE_LEFT_EDGE:
                    turnCorrectionAmount = -turnCorrectionAmount
                self.__driveCorrected(velocity, turnCorrectionAmount, motorAcceleration)
                await runloop.sleep_ms(self.PID_LOOP_DELAY_MS)
        finally:
            motor_pair.stop(motor_pair.PAIR_1)
        if self.DEBUG:
            self.__printReport(
                "PID Black Line Follow",
                inputs,
                [
                    self.__travelResult(motor.relative_position(rightPort)),
                    ("Final Sensor Reflection", color_sensor.reflection(sensorPort)),
                ],
                callStartTime,
            )

    async def thatWasEasy(self, missionNumber=None):
        if not self.DEBUG:
            return
        for frequency, duration in self.RANDOM:
            await sound.beep(frequency, duration, self.RANDOM_OTHER, waveform=sound.WAVEFORM_SQUARE)
        print("That was easy!")
        if missionNumber is not None:
            print("Mission " + str(missionNumber) + " was a piece of cake.")
        print()

    async def selectMission(self, missions, calibrate=False):
        alphabet = "ABCDEFGHIJKLMN"
        selected = 0
        reflectionLetter = "M" if calibrate else "N"

        for letter, entry in missions.items():
            if (
                not isinstance(letter, str)
                or len(letter) != 1
                or letter not in alphabet
                or letter == reflectionLetter
                or (calibrate and letter == "N")
            ):
                raise ValueError("Unavailable mission letter: " + str(letter))
            if not isinstance(entry, (list, tuple)) or len(entry) != 2 or not callable(entry[0]):
                raise ValueError("Mission " + letter + " needs a (route function, button color) pair")

        def showSelection():
            letter = alphabet[selected]
            buttonColor = missions[letter][1] if letter in missions else color.WHITE
            light_matrix.write(letter)
            hub.light.color(0, buttonColor)
            hub.light.color(1, buttonColor)

        showSelection()
        while True:
            if hub.button.pressed(hub.button.RIGHT):
                step, frequency = 1, 85
            elif hub.button.pressed(hub.button.LEFT):
                step, frequency = -1, 300
            elif hub.button.pressed(3):
                letter = alphabet[selected]
                showSelection()
                try:
                    if letter == reflectionLetter:
                        reading = self.readReflection()
                        light_matrix.write(str(reading), 100, 700)
                        print("Right sensor reflection:", reading)
                        print("Black threshold:", self.LIGHT_REFLECTIONS["BLACK"])
                    elif calibrate and letter == "N":
                        threshold = self.calibrateBlackLine()
                        light_matrix.write(str(threshold))
                        print("Black threshold:", threshold)
                        sound.beep(freq=1000, volume=100, duration=250)
                    elif letter in missions:
                        print("Running mission " + letter + ".")
                        mission, _ = missions[letter]
                        await mission(self)
                except Exception as error:
                    _showFault(stopMotors=True)
                    print("Selection " + letter + " stopped:", type(error).__name__, error)
                while hub.button.pressed(3):
                    await runloop.sleep_ms(self.LOOP_DELAY_MS)
                continue
            else:
                await runloop.sleep_ms(self.LOOP_DELAY_MS)
                continue

            await runloop.sleep_ms(250)
            selected = (selected + step) % len(alphabet)
            showSelection()
            sound.beep(freq=frequency, volume=100, duration=250)
'''

exportLibrary("Rockstar_lib.py", ROCKSTAR_SOURCE)

readDirectory()
