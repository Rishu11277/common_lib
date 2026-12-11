from hub import port
import color
import motor
import runloop

from Rockstar_lib import RW, runProgram


async def _approachMission1(robot: RW, reverseDistance, pivotDegrees) -> None:
    await robot.moveForward(93.3, velocityPercentage=100)
    await robot.moveForward(reverseDistance, velocityPercentage=100)
    await robot.turn(pivotDegrees, turnType="PIVOT")
    await robot.moveForward(57.85, velocityPercentage=100)
    await robot.arcTurn(8.8, 45, velocityPercentage=40)


async def _runMission1(robot: RW) -> None:
    await _approachMission1(robot, -43.15, -23.56)
    await robot.moveForward(58.8, velocityPercentage=100, acceleration=544.55, deceleration=217.8)


async def _finishMission2(robot: RW, attachmentDegrees, attachmentSpeed, **reverseSettings) -> None:
    await motor.run_for_degrees(port.C, attachmentDegrees, attachmentSpeed)
    await robot.moveForward(-39.2, velocityPercentage=100, **reverseSettings)
    motor.run_for_degrees(port.C, -attachmentDegrees, 1110)
    await robot.moveForward(-19.6, velocityPercentage=100)


async def _runMission3(robot: RW) -> None:
    motor.run_for_degrees(port.C, 2000, 1110)
    await runloop.sleep_ms(500)
    await robot.moveForward(46.65, velocityPercentage=100, acceleration=272.25, deceleration=54.45)
    motor.run_for_degrees(port.C, -1800, 1110)
    await robot.moveForward(-47.25, velocityPercentage=100, acceleration=544.55, deceleration=217.8)


async def runMission2_3_1(robot: RW) -> None:
    await robot.proportionalTurn(40, velocityPercentage=25, turnType="PIVOT")
    await robot.moveStraightGyro(35.3, velocityPercentage=100)
    await _finishMission2(robot, 980, 1000, acceleration=544.55, deceleration=217.8)

    await runloop.sleep_ms(2_000)
    await _runMission3(robot)
    await runloop.sleep_ms(10_000)
    await _runMission1(robot)


async def runMission1Variant(robot: RW) -> None:
    await _approachMission1(robot, -41.15, -23.5)


async def runMission2Variant(robot: RW) -> None:
    await robot.proportionalTurn(35, 25, "PIVOT")
    await robot.moveStraightGyro(34.9, velocityPercentage=100)
    await _finishMission2(robot, 1000, 1110)


async def runMission2and3Variant(robot: RW) -> None:
    motor.run_for_degrees(port.C, 1600, 1110)
    await robot.moveStraightGyro(47.05, velocityPercentage=80, acceleration=54.45)
    motor.run_for_degrees(port.C, -1600, 1110)
    await robot.moveStraightGyro(-46.85, velocityPercentage=40, acceleration=544.55)
    await robot.moveStraightGyro(-9.8, velocityPercentage=100)
    await robot.turn(42, turnType="PIVOT")
    await robot.moveStraightGyro(46.05, velocityPercentage=40, correctionMultiplier=-1.5)
    await motor.run_for_degrees(port.C, 850, 1110)
    await robot.moveStraightGyro(-46.05, velocityPercentage=40, correctionMultiplier=-1.5)
    await motor.run_for_degrees(port.C, -800, 1110)


async def main() -> None:
    robot = RW()
    robot.initializeRobot()
    missions = {
        "A": (runMission2_3_1, color.GREEN),
        "B": (_runMission3, color.AZURE),
        "C": (_runMission1, color.ORANGE),
    }
    await robot.selectMission(missions)


runloop.run(runProgram(main))
