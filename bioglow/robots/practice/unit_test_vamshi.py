from hub import port
import runloop
import time

from Rockstar_lib import RW


async def main():
    robot = RW(robot="Pez", leftMotorPort=port.A, rightMotorPort=port.E, CENTIMETERS=False)
    robot.initializeRobot()

    print("Type '1' or '2' to select the mission.")
    mission = input("Which mission do you want to run? ")
    if mission == "1":
        await robot.displayMessage("M1")
        await robot.moveStraightGyro(4, velocityPercentage=50)
        time.sleep(0.5)
    elif mission == "2":
        await robot.displayMessage("M2")
        await robot.moveStraightGyro(-3, velocityPercentage=15)
        time.sleep(0.5)
    else:
        await robot.displayMessage("ERR")


runloop.run(main())
