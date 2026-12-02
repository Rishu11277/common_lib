from hub import port
import runloop

from Rockstar_lib import RW


async def main():
    robot = RW(robot="Pez", leftMotorPort=port.A, rightMotorPort=port.E, CENTIMETERS=False)
    robot.initializeRobot()
    await robot.moveStraightGyro(3, velocityPercentage=25)
    await robot.displayMessage("done:)")
    await robot.moveStraightGyro(-4, velocityPercentage=25)


runloop.run(main())
