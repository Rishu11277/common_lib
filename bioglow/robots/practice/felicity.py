from hub import port
import color
import hub
import runloop
import time

from Rockstar_lib import RW


async def _runMission7(robot):
    # Humongous Fungus
    await robot.moveStraightUntilLine(color.BLACK, velocityPercentage=30)
    await robot.moveStraightGyro(-0.45, velocityPercentage=25)
    await robot.proportionalTurn(15, "SPIN", velocityPercentage=25)
    await robot.proportionalTurn(-15, "SPIN", velocityPercentage=25)


async def _runMission6(robot):
    # Leafcutter Frenzy
    await robot.moveStraightUntilLine(color.BLACK, velocityPercentage=50)
    await robot.proportionalTurn(-90, "SPIN", velocityPercentage=25)
    await robot.pidBlackLineFollow(1.4, port.F, 60, RW.BLACK_LINE_LEFT_EDGE,
                                   proportionalCoef=0.1, derivativeCoef=3.0, velocityPercentage=8)
    await robot.proportionalTurn(-85, "SPIN", velocityPercentage=25)
    await robot.moveForward(-0.75, velocityPercentage=10)
    await robot.moveStraightGyro(0.75, velocityPercentage=50, acceleration=21.8,
                                 brakeStartPercentage=0.8, correctionMultiplier=-3.5)


async def _runMission11(robot):
    # Window to the Past
    await robot.proportionalTurn(-95, "SPIN", velocityPercentage=25)
    await robot.moveStraightGyro(4, velocityPercentage=75, acceleration=21.8,
                                 brakeStartPercentage=0.8, correctionMultiplier=-3.5)


async def runMission7_6_11(robot):
    await _runMission7(robot)
    await _runMission6(robot)
    await _runMission11(robot)


async def _runMission13(robot):
    # Keystone Species, available to run independently.
    await robot.moveStraightGyro(3.7, velocityPercentage=40)
    await robot.proportionalTurn(45, "PIVOT")
    await robot.moveStraightGyro(0.25, velocityPercentage=30)


async def main():
    print("Starting program.")
    robot = RW(CENTIMETERS=False)
    robot.initializeRobot()

    selected = 0
    colors = (color.GREEN, color.AZURE, color.ORANGE, color.MAGENTA, color.YELLOW, color.PURPLE)
    hub.light.color(0, colors[0])
    hub.light.color(1, colors[0])

    while True:
        if hub.button.pressed(hub.button.RIGHT):
            step, frequency = 1, 85
        elif hub.button.pressed(hub.button.LEFT):
            step, frequency = -1, 300
        elif hub.button.pressed(3):  # Bluetooth button
            if 1 <= selected <= 4:
                print("Running mission " + str(selected) + ".")
                if selected == 1:
                    await runMission7_6_11(robot)
            continue
        else:
            await runloop.sleep_ms(robot.LOOP_DELAY_MS)
            continue

        time.sleep(0.25)
        selected += step
        hub.light_matrix.write(str(selected))
        buttonColor = colors[selected % len(colors)]
        hub.light.color(0, buttonColor)
        hub.light.color(1, buttonColor)
        hub.sound.beep(freq=frequency, volume=100, duration=250)


runloop.run(main())
