from hub import port
import color
import motor
import runloop
import time

from Rockstar_lib import RW, selectMission


async def _runMission7Old(robot: RW) -> None:
    # Humongous Fungus with a black line approach.
    await robot.moveStraightGyro(3.5, velocityPercentage=30)
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=30)
    await robot.moveStraightGyro(0.03, velocityPercentage=5)
    await robot.moveStraightGyro(-0.6, velocityPercentage=10)
    await robot.proportionalTurn(15, velocityPercentage=20, turnType="SPIN")
    await robot.proportionalTurn(-12, velocityPercentage=20, turnType="SPIN")


async def _runMission7Alt(robot: RW) -> None:
    # Humongous Fungus with a gyro approach.
    await robot.moveStraightGyro(4.02, velocityPercentage=30)
    await robot.moveStraightGyro(-0.7, velocityPercentage=10)
    await robot.proportionalTurn(15, velocityPercentage=20, turnType="SPIN")
    await robot.proportionalTurn(-12, velocityPercentage=20, turnType="SPIN")


async def _runMission7(robot: RW) -> None:
    # Mission 7 (Humongous Fungus)
    motor.run_for_degrees(port.C, 500, 1110)
    await robot.moveStraightGyro(3.5, velocityPercentage=60)
    await motor.run_for_degrees(port.C, 1300, 1110)
    await robot.moveStraightGyro(0.2, velocityPercentage=40)
    motor.run_for_degrees(port.C, 600, 1110)
    await robot.moveStraightGyro(-0.15, velocityPercentage=50)


async def _runMission6(robot: RW, forwardRotations=0.51) -> None:
    # Mission 6 (Leafcutter Frenzy)
    # Older callers pass forwardRotations. Both routes use the calibrated 0.5-rotation move below.
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=50)
    motor.run_for_degrees(port.C, 600, 1110)
    await robot.proportionalTurn(-85, velocityPercentage=20, turnType="SPIN")
    await robot.moveStraightGyro(1.7, velocityPercentage=50, acceleration=400, brakeStartPercentage=0.8, correctionMultiplier=-3.5)
    await robot.proportionalTurn(120, turnType="SPIN")
    time.sleep(0.25)
    await robot.squareUpOnLine(lineColor=color.BLACK, velocityPercentage=15, acceleration=500)
    await robot.moveForward(0.5, velocityPercentage=10)
    await robot.squareUpOnLine(lineColor=color.BLACK, velocityPercentage=-15, acceleration=500)


async def _runMission11(robot: RW) -> None:
    # Mission 11 (Window to the Past)
    await robot.proportionalTurn(83, velocityPercentage=25, turnType="SPIN")
    await robot.moveStraightGyro(2, velocityPercentage=75, acceleration=400, brakeStartPercentage=0.8, correctionMultiplier=-3.5)
    await robot.arcTurn(42, 40, velocityPercentage=50)


async def runMission7_6_11(robot: RW) -> None:
    await _runMission7(robot)
    await _runMission6(robot)
    await _runMission11(robot)


async def runMission7Only(robot: RW) -> None:
    await _runMission7(robot)
    await robot.moveForward(-3.5, velocityPercentage=100, acceleration=10000, deceleration=4000)


def _liftUnusedAttachment():
    motor.run_for_degrees(port.C, 2500, 1110)


async def runMission6_11(robot: RW) -> None:
    _liftUnusedAttachment()
    await robot.moveStraightGyro(3.3, velocityPercentage=65)
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=30)
    await _runMission6(robot, 0.64)
    await _runMission11(robot)


async def runMission11Only(robot: RW) -> None:
    _liftUnusedAttachment()
    await robot.moveStraightGyro(3.4, velocityPercentage=75, acceleration=400, brakeStartPercentage=0.8, correctionMultiplier=-3.5)
    await robot.arcTurn(8, -175, velocityPercentage=50)
    await robot.moveStraightGyro(0.2, velocityPercentage=25)
    await robot.arcTurn(2, -25, velocityPercentage=25)
    await robot.moveForward(2.8, velocityPercentage=75)


async def _runMission13(robot: RW) -> None:
    # Mission 13 (Keystone Species)
    await robot.moveStraightGyro(3.7, velocityPercentage=40)
    await robot.proportionalTurn(45, turnType="PIVOT")
    await robot.moveStraightGyro(0.25, velocityPercentage=30)


async def _runMission12(robot: RW) -> None:
    # Mission 12 (Forest Elder)
    await motor.run_for_degrees(port.D, -120, 400)
    await robot.moveStraightGyro(-0.37, velocityPercentage=30)
    await robot.proportionalTurn(-30, turnType="PIVOT")
    await robot.arcTurn(42, 85, velocityPercentage=-50)


async def runMission13_12(robot: RW) -> None:
    await _runMission13(robot)
    await _runMission12(robot)


async def runMission15(robot: RW) -> None:
    # Mission 15 (Biocentric Architecture)
    await robot.moveStraightGyro(1.25, velocityPercentage=25)
    time.sleep(0.25)
    await robot.moveStraightGyro(-1.75, velocityPercentage=60, acceleration=8000)


_runMission15 = runMission15


async def main() -> None:
    robot = RW(CENTIMETERS=False)
    robot.initializeRobot()
    missions = (runMission7_6_11, runMission13_12, runMission15, runMission7Only, runMission6_11, runMission11Only, None)
    colors = (color.PURPLE, color.AZURE, color.ORANGE, color.MAGENTA, color.YELLOW, color.GREEN)
    await selectMission(robot, missions, colors, calibrate=True)


runloop.run(main())
