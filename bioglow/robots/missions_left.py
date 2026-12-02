"""Drive distances (cm) and acceleration and deceleration (cm/s²) are rounded to the nearest 0.05."""

from hub import port
import color
import motor
import runloop
import time

from Rockstar_lib import RW, selectMission


async def _runMission1(robot: RW) -> None:
    # Mission 1 (Drone Survey)
    await robot.moveForward(93.3, velocityPercentage=100)
    await robot.moveForward(-43.15, velocityPercentage=100)
    await robot.turn(-23.56, turnType="PIVOT")
    await robot.moveForward(57.85, velocityPercentage=100)
    await robot.arcTurn(8.8, 45, velocityPercentage=40)
    await robot.moveForward(58.8, velocityPercentage=100, acceleration=544.55, deceleration=217.8)


async def _runMission2(robot: RW) -> None:
    # Mission 2 (Exploding Seeds)
    await robot.proportionalTurn(40, velocityPercentage=25, turnType="PIVOT")
    await robot.moveStraightGyro(35.3, velocityPercentage=100)
    await motor.run_for_degrees(port.C, 980, 1000)
    await robot.moveForward(-39.2, velocityPercentage=100, acceleration=544.55, deceleration=217.8)

    # Lower the attachment while backing up to square against the wall.
    motor.run_for_degrees(port.C, -980, 1110)
    await robot.moveForward(-19.6, velocityPercentage=100)


async def _runMission3(robot: RW) -> None:
    # Mission 3 (Flip the Rock)
    motor.run_for_degrees(port.C, 2000, 1110)
    time.sleep(0.5)  # Give the attachment time to lift before driving forward.
    await robot.moveForward(46.65, velocityPercentage=100, acceleration=272.25, deceleration=54.45)
    motor.run_for_degrees(port.C, -1800, 1110)
    await robot.moveForward(-47.25, velocityPercentage=100, acceleration=544.55, deceleration=217.8)


async def runMission2and3(robot: RW) -> None:
    await _runMission2(robot)
    time.sleep(2)
    await _runMission3(robot)


async def runMission2and3and1(robot: RW) -> None:
    await runMission2and3(robot)
    time.sleep(10)
    await _runMission1(robot)


async def main() -> None:
    robot = RW()
    robot.initializeRobot()
    missions = (runMission2and3and1, _runMission3, _runMission1, None)
    colors = (color.GREEN, color.AZURE, color.ORANGE, color.MAGENTA, color.YELLOW, color.PURPLE)
    await selectMission(robot, missions, colors)


runloop.run(main())
