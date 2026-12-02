"""Alternate left-side practice runs from ZZZ_ML. Call one with an initialized rotation-mode RW."""
from hub import port
import motor


async def runMission1(robot):
    # Drone Survey
    await robot.moveForward(4.76, velocityPercentage=100)
    await robot.moveForward(-2.1, velocityPercentage=100)
    await robot.turn(-23.5, turnType="PIVOT")
    await robot.moveForward(2.95, velocityPercentage=100)
    await robot.arcTurn(8.8, 45, velocityPercentage=37.4)


async def runMission2(robot):
    # Exploding Seeds
    await robot.proportionalTurn(35, "PIVOT", velocityPercentage=25)
    await robot.moveStraightGyro(1.78, velocityPercentage=100)
    await motor.run_for_degrees(port.C, 1000, 1110)
    await robot.moveForward(-2, velocityPercentage=100)
    motor.run_for_degrees(port.C, -1000, 1110)
    await robot.moveForward(-1, velocityPercentage=100)


async def runMission2and3(robot):
    # This practice route starts with Flip the Rock, then runs Exploding Seeds.
    motor.run_for_degrees(port.C, 1600, 1110)
    await robot.moveStraightGyro(2.40, velocityPercentage=80, acceleration=1000)
    motor.run_for_degrees(port.C, -1600, 1110)
    await robot.moveStraightGyro(-2.39, velocityPercentage=40, acceleration=10000)
    await robot.moveStraightGyro(-0.5, velocityPercentage=100)
    await robot.turn(42, turnType="PIVOT")
    await robot.moveStraightGyro(2.35, velocityPercentage=40, correctionMultiplier=-1.5)
    await motor.run_for_degrees(port.C, 850, 1110)
    await robot.moveStraightGyro(-2.35, velocityPercentage=40, correctionMultiplier=-1.5)
    await motor.run_for_degrees(port.C, -800, 1110)
