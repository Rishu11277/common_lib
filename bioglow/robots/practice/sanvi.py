import runloop

from Rockstar_lib import RW


async def runMission3(robot):
    # Flip the Rock
    await robot.moveForward(2.38, velocityPercentage=40)
    await robot.moveForward(-2.35, velocityPercentage=100)


async def main():
    print("Starting program.")
    robot = RW(robot="Ash", CENTIMETERS=False)
    robot.initializeRobot()
    await runMission3(robot)


runloop.run(main())
