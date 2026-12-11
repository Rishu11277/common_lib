from hub import port
import color
import motor
import runloop

from Rockstar_lib import RW, runProgram


async def _runMission7(robot: RW) -> None:
    motor.run_for_degrees(port.C, 500, 1110)
    await robot.moveStraightGyro(68.6, velocityPercentage=60)
    await motor.run_for_degrees(port.C, 1300, 1110)
    await robot.moveStraightGyro(3.9, velocityPercentage=40)
    motor.run_for_degrees(port.C, 600, 1110)
    await robot.moveStraightGyro(-2.95, velocityPercentage=50)


async def _runMissions6And11(robot: RW) -> None:
    # Leafcutter Frenzy
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=50)
    motor.run_for_degrees(port.C, 600, 1110)
    await robot.proportionalTurn(-85, velocityPercentage=20, turnType="SPIN")
    await robot.moveStraightGyro(
        33.35, velocityPercentage=50,
        acceleration=21.8, brakeStartPercentage=0.8, correctionMultiplier=-3.5,
    )
    await robot.proportionalTurn(120, turnType="SPIN")
    await runloop.sleep_ms(250)
    await robot.squareUpOnLine(lineColor=color.BLACK, velocityPercentage=15, acceleration=27.25)
    await robot.moveForward(9.8, velocityPercentage=10)
    await robot.squareUpOnLine(lineColor=color.BLACK, velocityPercentage=-15, acceleration=27.25)

    # Window to the Past
    await robot.proportionalTurn(83, velocityPercentage=25, turnType="SPIN")
    await robot.moveStraightGyro(
        39.2, velocityPercentage=75,
        acceleration=21.8, brakeStartPercentage=0.8, correctionMultiplier=-3.5,
    )
    await robot.arcTurn(42, 40, velocityPercentage=50)


async def runMission7_6_11(robot: RW) -> None:
    await _runMission7(robot)
    await _runMissions6And11(robot)


async def runMission7Only(robot: RW) -> None:
    await _runMission7(robot)
    await robot.moveForward(-68.6, velocityPercentage=100, acceleration=544.55, deceleration=217.8)


def _raiseAttachmentForRerun():
    motor.run_for_degrees(port.C, 2500, 1110)


async def runMission6_11(robot: RW) -> None:
    _raiseAttachmentForRerun()
    await robot.moveStraightGyro(64.7, velocityPercentage=65)
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=30)
    await _runMissions6And11(robot)


async def runMission11Only(robot: RW) -> None:
    _raiseAttachmentForRerun()
    await robot.moveStraightGyro(
        66.65, velocityPercentage=75,
        acceleration=21.8, brakeStartPercentage=0.8, correctionMultiplier=-3.5,
    )
    await robot.arcTurn(8, -175, velocityPercentage=50)
    await robot.moveStraightGyro(3.9, velocityPercentage=25)
    await robot.arcTurn(2, -25, velocityPercentage=25)
    await robot.moveForward(54.9, velocityPercentage=75)


async def runMission13_12(robot: RW) -> None:
    # Keystone Species
    await robot.moveStraightGyro(72.55, velocityPercentage=40)
    await robot.proportionalTurn(45, turnType="PIVOT")
    await robot.moveStraightGyro(4.9, velocityPercentage=30)

    # Forest Elder
    await motor.run_for_degrees(port.D, -120, 400)
    await robot.moveStraightGyro(-7.25, velocityPercentage=30)
    await robot.proportionalTurn(-30, turnType="PIVOT")
    await robot.arcTurn(42, 85, velocityPercentage=-50)


async def runMission15(robot: RW) -> None:
    await robot.moveStraightGyro(24.5, velocityPercentage=25)
    await runloop.sleep_ms(250)
    await robot.moveStraightGyro(-34.3, velocityPercentage=60, acceleration=435.65)


async def _finishMission7Approach(robot: RW, reverseDistance) -> None:
    await robot.moveStraightGyro(reverseDistance, velocityPercentage=10)
    await robot.proportionalTurn(15, velocityPercentage=20, turnType="SPIN")
    await robot.proportionalTurn(-12, velocityPercentage=20, turnType="SPIN")


async def runMission7LineApproach(robot: RW) -> None:
    await robot.moveStraightGyro(68.6, velocityPercentage=30)
    await robot.moveStraightUntilLine(lineColor=color.BLACK, velocityPercentage=30)
    await robot.moveStraightGyro(0.6, velocityPercentage=5)
    await _finishMission7Approach(robot, -11.75)


async def runMission7GyroApproach(robot: RW) -> None:
    await robot.moveStraightGyro(78.8, velocityPercentage=30)
    await _finishMission7Approach(robot, -13.7)


async def main() -> None:
    robot = RW()
    robot.initializeRobot()
    missions = {
        "A": (runMission7_6_11, color.PURPLE),
        "B": (runMission13_12, color.AZURE),
        "C": (runMission15, color.ORANGE),
        "D": (runMission7Only, color.MAGENTA),
        "E": (runMission6_11, color.YELLOW),
        "F": (runMission11Only, color.GREEN),
    }
    await robot.selectMission(missions, calibrate=True)


runloop.run(runProgram(main))
