from hub import port
import color
import motor
import runloop
import time

from Rockstar_lib import RW, selectMission


async def _runMission1(robot: RW) -> None:
    # Mission 1 (Drone Survey)
    await robot.moveForward(4.76, velocityPercentage=100)
    await robot.moveForward(-2.2, velocityPercentage=100)
    await robot.turn(-23.56, turnType="PIVOT")
    await robot.moveForward(2.95, velocityPercentage=100)
    await robot.turn(45, turnType="CAR")
    await robot.moveForward(3, velocityPercentage=100, acceleration=10000, deceleration=4000)


async def _runMission2(robot: RW) -> None:
    # Mission 2 (Exploding Seeds)
    await robot.proportionalTurn(40, velocityPercentage=25, turnType="PIVOT")
    await robot.moveStraightGyro(1.8, velocityPercentage=100)
    await motor.run_for_degrees(port.C, 980, 1000)
    await robot.moveForward(-2, velocityPercentage=100, acceleration=10000, deceleration=4000)

    # Lower the attachment while backing up to square against the wall.
    motor.run_for_degrees(port.C, -980, 1110)
    await robot.moveForward(-1, velocityPercentage=100)


async def _runMission3(robot: RW) -> None:
    # Mission 3 (Flip the Rock)
    motor.run_for_degrees(port.C, 2000, 1110)
    time.sleep(0.5)  # Give the attachment time to lift before driving forward.
    await robot.moveForward(2.38, velocityPercentage=100, acceleration=5000, deceleration=1000)
    motor.run_for_degrees(port.C, -1800, 1110)
    await robot.moveForward(-2.41, velocityPercentage=100, acceleration=10000, deceleration=4000)


async def runMission2and3(robot: RW) -> None:
    await _runMission2(robot)
    time.sleep(2)
    await _runMission3(robot)


async def runMission2and3and1(robot: RW) -> None:
    await runMission2and3(robot)
    time.sleep(10)
    await _runMission1(robot)


async def main() -> None:
    robot = RW(CENTIMETERS=False)
    robot.initializeRobot()
    missions = (runMission2and3and1, _runMission3, _runMission1, None)
    colors = (color.GREEN, color.AZURE, color.ORANGE, color.MAGENTA, color.YELLOW, color.PURPLE)
    await selectMission(robot, missions, colors)


runloop.run(main())
