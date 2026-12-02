"""Compatibility API for SPIKE programs written for the original Combined library."""

import color
from hub import port
from Rockstar_lib import RW


MEDIUM_MOTOR_MAX_VELOCITY = RW.MOTOR_MAX_VELOCITIES["MEDIUM"]
WHEEL_MOTOR_MAX_VELOCITY = RW.WHEEL_MAX_VELOCITY
LEFT_WHEEL_PORT = port.A
RIGHT_WHEEL_PORT = port.B
WHEEL_BASE_IN_CENTIMETERS = 8.8
BLACK_LINE_LIGHT_REFLECTION = RW.LIGHT_REFLECTIONS["BLACK"]
WHITE_LINE_LIGHT_REFLECTION = RW.LIGHT_REFLECTIONS["WHITE"]
BLACK_LINE_RIGHT_EDGE = RW.BLACK_LINE_RIGHT_EDGE
BLACK_LINE_LEFT_EDGE = RW.BLACK_LINE_LEFT_EDGE


def _makeRobot(name, left, right):
    robot = RW(robot=name, leftMotorPort=left, rightMotorPort=right, CENTIMETERS=False)
    robot.LIGHT_REFLECTIONS = dict(robot.LIGHT_REFLECTIONS)
    return robot


_robot = _makeRobot("Misty", LEFT_WHEEL_PORT, RIGHT_WHEEL_PORT)


def _activeRobot():
    # Existing programs tune the module constants between moves.
    _robot.PORTS["LEFT_MOTOR"] = LEFT_WHEEL_PORT
    _robot.PORTS["RIGHT_MOTOR"] = RIGHT_WHEEL_PORT
    _robot.WHEEL_MAX_VELOCITY = WHEEL_MOTOR_MAX_VELOCITY
    _robot.WHEEL_BASE_IN_CENTIMETERS = WHEEL_BASE_IN_CENTIMETERS
    _robot.LIGHT_REFLECTIONS["BLACK"] = BLACK_LINE_LIGHT_REFLECTION
    _robot.LIGHT_REFLECTIONS["WHITE"] = WHITE_LINE_LIGHT_REFLECTION
    return _robot


def initializeRobot(name, mainPortLeft=LEFT_WHEEL_PORT, mainPortRight=RIGHT_WHEEL_PORT):
    global _robot, LEFT_WHEEL_PORT, RIGHT_WHEEL_PORT
    LEFT_WHEEL_PORT, RIGHT_WHEEL_PORT = mainPortLeft, mainPortRight
    _robot = _makeRobot(name, mainPortLeft, mainPortRight)
    configuration = _robot.initializeRobot()
    print("initializeRobot: Complete")
    return configuration


def resetEverything():
    _activeRobot().resetEverything()
    print("resetEverything: Complete")


async def displayMessage(messageToDisplay):
    await _robot.displayMessage(messageToDisplay)


async def moveForward(rotations, velocityPercentage=25, acceleration=500, deceleration=1000):
    await _activeRobot().moveForward(rotations, velocityPercentage, acceleration, deceleration)


async def moveBackward(rotations, velocityPercentage=25, acceleration=500, deceleration=1000):
    await _activeRobot().moveForward(-rotations, velocityPercentage, acceleration, deceleration)


async def moveForwardGyro(stoppingRotations, velocityPercentage=25, acceleration=500, brakeStartValue=0.9, correctionMultiplier=-3.5):
    await _activeRobot().moveStraightGyro(stoppingRotations, velocityPercentage, acceleration, brakeStartValue, correctionMultiplier)


async def moveBackwardGyro(stoppingRotations, velocityPercentage=25, acceleration=500, brakeStartValue=0.9, correctionMultiplier=-3.5):
    await _activeRobot().moveStraightGyro(-stoppingRotations, velocityPercentage, acceleration, brakeStartValue, correctionMultiplier)


async def pivotTurnRight(degreesToTurn, velocityPercentage=25):
    await _activeRobot().turn(degreesToTurn, velocityPercentage, "PIVOT")


async def pivotTurnLeft(degreesToTurn, velocityPercentage=25):
    await _activeRobot().turn(-degreesToTurn, velocityPercentage, "PIVOT")


async def spinTurnRight(degreesToTurn, velocityPercentage=25):
    await _activeRobot().turn(degreesToTurn, velocityPercentage, "SPIN")


async def spinTurnLeft(degreesToTurn, velocityPercentage=25):
    await _activeRobot().turn(-degreesToTurn, velocityPercentage, "SPIN")


async def arcTurnRight(radiusInCm, degreesToTurn, velocityPercentage=20):
    await _activeRobot().arcTurn(radiusInCm, degreesToTurn, velocityPercentage)


async def arcTurnLeft(radiusInCm, degreesToTurn, velocityPercentage=20):
    await _activeRobot().arcTurn(radiusInCm, -degreesToTurn, velocityPercentage)


async def proportionalPivotTurnRight(degreesToTurn, velocityPercentage=40, timeout=2.0):
    await _activeRobot().proportionalTurn(degreesToTurn, "PIVOT", velocityPercentage, timeout)


async def proportionalPivotTurnLeft(degreesToTurn, velocityPercentage=40, timeout=2.0):
    await _activeRobot().proportionalTurn(-degreesToTurn, "PIVOT", velocityPercentage, timeout)


async def proportionalSpinTurnRight(degreesToTurn, velocityPercentage=30, timeout=2.0):
    await _activeRobot().proportionalTurn(degreesToTurn, "SPIN", velocityPercentage, timeout)


async def proportionalSpinTurnLeft(degreesToTurn, velocityPercentage=30, timeout=2.0):
    await _activeRobot().proportionalTurn(-degreesToTurn, "SPIN", velocityPercentage, timeout)


async def moveStraightUntilLine(leftLightSensorPort, rightLightSensorPort, lineColor, bothSensorsOnLine=False, velocityPercentage=25, acceleration=500):
    return await _activeRobot().moveStraightUntilLine(
        lineColor, bothSensorsOnLine, velocityPercentage, acceleration,
        leftLightSensorPort=leftLightSensorPort, rightLightSensorPort=rightLightSensorPort,
    )


async def getSecondLightSensorOnLine(leftLightSensorPort, rightLightSensorPort, lineColor, velocityPercentage=25, acceleration=500):
    await _activeRobot().getSecondLightSensorOnLine(
        lineColor, velocityPercentage, acceleration,
        leftLightSensorPort=leftLightSensorPort, rightLightSensorPort=rightLightSensorPort,
    )


async def squareUpOnLine(leftLightSensorPort, rightLightSensorPort, lineColor, velocityPercentage=15, acceleration=500):
    await _activeRobot().squareUpOnLine(lineColor, velocityPercentage, acceleration,
                                      leftLightSensorPort=leftLightSensorPort, rightLightSensorPort=rightLightSensorPort)


async def squareUpOnBlackLine(leftLightSensorPort, rightLightSensorPort, velocityPercentage=15, acceleration=500):
    await squareUpOnLine(leftLightSensorPort, rightLightSensorPort, color.BLACK, velocityPercentage, acceleration)


async def squareUpOnWall(seconds=1.0, velocityPercentage=100, acceleration=1000, deceleration=1000):
    await _activeRobot().squareUpOnWall(seconds, velocityPercentage, acceleration, deceleration)


async def pidBlackLineFollow(rotationsToMove, lightSensorPort, midPointReflectionPercentage, edgeToFollow,
                             proportionalCorrectionCoef=0.15, integralCorrectionCoef=0.0, derivativeCorrectionCoef=0.0,
                             velocityPercentage=10, acceleration=500):
    # Combined uses the speed sign for direction and the magnitude of the distance.
    distance = abs(rotationsToMove)
    edge = RW.BLACK_LINE_RIGHT_EDGE if edgeToFollow == BLACK_LINE_RIGHT_EDGE else RW.BLACK_LINE_LEFT_EDGE
    if velocityPercentage < 0:
        distance = -distance
        edge = RW.BLACK_LINE_LEFT_EDGE if edge == RW.BLACK_LINE_RIGHT_EDGE else RW.BLACK_LINE_RIGHT_EDGE
    await _activeRobot().pidBlackLineFollow(distance, lightSensorPort, midPointReflectionPercentage, edge,
                                    proportionalCorrectionCoef, integralCorrectionCoef, derivativeCorrectionCoef,
                                    abs(velocityPercentage), acceleration)
