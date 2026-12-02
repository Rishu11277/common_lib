"""Offline regression tests against the byronrockstars/common_lib routes at 9d53bfa.

Run from the repository root: python3 -B -m unittest discover -s bioglow/robots/tests
"""
import asyncio
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, call, create_autospec, patch

from spike_test_support import COLOR, PORT, ROBOT_DIR, HubTestCase


# Reference actions use signed wheel rotations and motor acceleration in degrees/s².
# Waiting for an attachment is distinct from starting it while continuing to drive.
fast_stop = dict(velocityPercentage=100, acceleration=10000, deceleration=4000)
gyro_approach = dict(acceleration=400, brakeStartPercentage=0.8, correctionMultiplier=-3.5)
mission1 = [
    call.moveForward(4.76, velocityPercentage=100), call.moveForward(-2.2, velocityPercentage=100),
    call.turn(-23.56, turnType="PIVOT"), call.moveForward(2.95, velocityPercentage=100),
    call.arcTurn(8.8, 45, velocityPercentage=40), call.moveForward(3, **fast_stop),
]
mission2 = [
    call.proportionalTurn(40, velocityPercentage=25, turnType="PIVOT"),
    call.moveStraightGyro(1.8, velocityPercentage=100),
    call.attachment(PORT.C, 980, 1000), call.wait_for_attachment(),
    call.moveForward(-2, **fast_stop), call.attachment(PORT.C, -980, 1110),
    call.moveForward(-1, velocityPercentage=100),
]
mission3 = [
    call.attachment(PORT.C, 2000, 1110), call.pause(0.5),
    call.moveForward(2.38, velocityPercentage=100, acceleration=5000, deceleration=1000),
    call.attachment(PORT.C, -1800, 1110), call.moveForward(-2.41, **fast_stop),
]
mission7 = [
    call.attachment(PORT.C, 500, 1110), call.moveStraightGyro(3.5, velocityPercentage=60),
    call.attachment(PORT.C, 1300, 1110), call.wait_for_attachment(),
    call.moveStraightGyro(0.2, velocityPercentage=40), call.attachment(PORT.C, 600, 1110),
    call.moveStraightGyro(-0.15, velocityPercentage=50),
]
mission6 = [
    call.moveStraightUntilLine(lineColor=COLOR.BLACK, velocityPercentage=50),
    call.attachment(PORT.C, 600, 1110), call.proportionalTurn(-85, velocityPercentage=20, turnType="SPIN"),
    call.moveStraightGyro(1.7, velocityPercentage=50, **gyro_approach),
    call.proportionalTurn(120, turnType="SPIN"), call.pause(0.25),
    call.squareUpOnLine(lineColor=COLOR.BLACK, velocityPercentage=15, acceleration=500),
    call.moveForward(0.5, velocityPercentage=10),
    call.squareUpOnLine(lineColor=COLOR.BLACK, velocityPercentage=-15, acceleration=500),
]
mission11 = [
    call.proportionalTurn(83, velocityPercentage=25, turnType="SPIN"),
    call.moveStraightGyro(2, velocityPercentage=75, **gyro_approach),
    call.arcTurn(42, 40, velocityPercentage=50),
]
mission13_12 = [
    call.moveStraightGyro(3.7, velocityPercentage=40), call.proportionalTurn(45, turnType="PIVOT"),
    call.moveStraightGyro(0.25, velocityPercentage=30), call.attachment(PORT.D, -120, 400),
    call.wait_for_attachment(), call.moveStraightGyro(-0.37, velocityPercentage=30),
    call.proportionalTurn(-30, turnType="PIVOT"), call.arcTurn(42, 85, velocityPercentage=-50),
]
mission15 = [
    call.moveStraightGyro(1.25, velocityPercentage=25), call.pause(0.25),
    call.moveStraightGyro(-1.75, velocityPercentage=60, acceleration=8000),
]
mission6_11_rerun = [
    call.attachment(PORT.C, 2500, 1110), call.moveStraightGyro(3.3, velocityPercentage=65),
    call.moveStraightUntilLine(lineColor=COLOR.BLACK, velocityPercentage=30),
] + mission6 + mission11
mission11_rerun = [
    call.attachment(PORT.C, 2500, 1110), call.moveStraightGyro(3.4, velocityPercentage=75, **gyro_approach),
    call.arcTurn(8, -175, velocityPercentage=50), call.moveStraightGyro(0.2, velocityPercentage=25),
    call.arcTurn(2, -25, velocityPercentage=25), call.moveForward(2.8, velocityPercentage=75),
]


def mission_centimeters(rotations):
    # One rotation is 19.6035381584 cm. There are twenty 0.05 cm steps per cm.
    return round(rotations * 19.6035381584 * 20) / 20


def as_centimeter_action(action):
    name, args, kwargs = action
    if name in ("moveForward", "moveStraightGyro"):
        args = (mission_centimeters(args[0]), *args[1:])
    # The competition scripts express physical rates on the same 0.05 grid as distances.
    kwargs = dict(kwargs)
    for rate in ("acceleration", "deceleration"):
        if rate in kwargs:
            kwargs[rate] = mission_centimeters(kwargs[rate] / 360)
    return getattr(call, name)(*args, **kwargs)


class MissionParityTests(HubTestCase):
    def setUp(self):
        super().setUp()
        self.left = self.load_program("missions_left")
        self.right = self.load_program("missions_right")

    async def check_menu(self, program, expected, calibrate):
        select = AsyncMock()
        with patch.object(program, "selectMission", select):
            await program.main()
        robot, routes, _ = select.await_args.args
        self.assertTrue(robot.CENTIMETERS)
        self.assertEqual(select.await_args.kwargs.get("calibrate", False), calibrate)
        self.assertEqual(len(routes), len(expected))

        for slot, (route, actions) in enumerate(zip(routes, expected)):
            with self.subTest(slot=slot):
                if actions is None:
                    self.assertIsNone(route)
                    continue
                trace = create_autospec(self.lib.RW, instance=True)
                trace.attach_mock(self.motor.run_for_degrees, "attachment")
                trace.attach_mock(self.clock.sleep, "pause")
                wait = Mock()
                trace.attach_mock(wait, "wait_for_attachment")

                # SPIKE starts the motor immediately, even if the caller never awaits it.
                class Attachment:
                    def __await__(self):
                        wait()
                        return iter(())

                self.motor.run_for_degrees.return_value = Attachment()
                await route(trace)
                self.assertEqual(trace.mock_calls, [as_centimeter_action(action) for action in actions])
                for action in {entry[0] for entry in actions}:
                    method = getattr(trace, action)
                    if isinstance(method, AsyncMock):
                        self.assertEqual(method.await_count, method.call_count, action)

    async def test_left_menu(self):
        await self.check_menu(self.left, [
            mission2 + [call.pause(2)] + mission3 + [call.pause(10)] + mission1,
            mission3, mission1, None,
        ], calibrate=False)

    async def test_right_menu(self):
        await self.check_menu(self.right, [
            mission7 + mission6 + mission11, mission13_12, mission15,
            mission7 + [call.moveForward(-3.5, **fast_stop)], mission6_11_rerun, mission11_rerun, None,
        ], calibrate=True)

    async def test_saved_mission7_alternatives(self):
        # These routes are available for practice outside the competition menu.
        alternatives = [
            (self.right._runMission7Old, [(3.5, 30), (0.03, 5), (-0.6, 10)]),
            (self.right._runMission7Alt, [(4.02, 30), (-0.7, 10)]),
        ]
        for route, drives in alternatives:
            with self.subTest(route=route.__name__):
                robot = create_autospec(self.lib.RW, instance=True)
                await route(robot)
                self.assertEqual(robot.moveStraightGyro.await_args_list, [
                    call(mission_centimeters(rotations), velocityPercentage=speed) for rotations, speed in drives
                ])

    async def test_rotation_mode_practice_routes_keep_their_motor_rates(self):
        runs = [
            (self.load_program("practice/felicity").runMission7_6_11, [(0.75, 400), (4, 400)]),
            (self.load_program("practice/left_variants").runMission2and3, [(2.4, 1000), (-2.39, 10000)]),
        ]
        attachment_done = asyncio.get_running_loop().create_future()
        attachment_done.set_result(self.motor.READY)
        self.motor.run_for_degrees.return_value = attachment_done
        for run, reference in runs:
            with self.subTest(run=run.__name__):
                robot = create_autospec(self.lib.RW, instance=True)
                await run(robot)
                rates = [(entry.args[0], entry.kwargs["acceleration"]) for entry in robot.moveStraightGyro.await_args_list
                         if "acceleration" in entry.kwargs]
                self.assertEqual(rates, [(distance, mission_centimeters(rate / 360)) for distance, rate in reference])

    async def test_default_distance_and_speed(self):
        robot = self.lib.RW(debug=False)
        await robot.moveForward(29.4)  # Rounded centimeter target for 1.5 rotations.
        self.pair.move_for_degrees.assert_awaited_once_with(
            1, 539, 0, velocity=277, stop="brake", acceleration=500, deceleration=1000,
        )

    async def test_explicit_rotation_mode(self):
        robot = self.lib.RW(CENTIMETERS=False, debug=False)
        await robot.moveForward(-1.5)
        self.pair.move_for_degrees.assert_awaited_once_with(
            1, -540, 0, velocity=277, stop="brake", acceleration=500, deceleration=1000,
        )

    async def test_default_gyro_speed(self):
        robot = self.lib.RW(debug=False)
        self.hub.motion_sensor.tilt_angles.return_value = (0, 0, 0)
        # 1.5 cm is just over 27 encoder degrees, so brake at 27 and finish at 28.
        self.motor.relative_position.side_effect = [0, 0, 27, 27, 28, 28]
        await robot.moveStraightGyro(1.5)
        self.assertEqual(self.pair.move_tank.call_args_list, [
            call(1, 277, 277, acceleration=500), call(1, 111, 111, acceleration=500),
        ])

    async def test_default_turn_power(self):
        robot = self.lib.RW(debug=False)
        self.hub.motion_sensor.tilt_angles.return_value = (0, 0, 0)
        await robot.turn(-45)
        # Give the spin one sample at zero yaw, then a sample at the target.
        self.hub.motion_sensor.tilt_angles.side_effect = [(0, 0, 0), (-450, 0, 0), (-450, 0, 0)]
        await robot.proportionalTurn(45, "SPIN")
        self.assertEqual(self.pair.move_tank.call_args_list, [
            call(1, 0, 277), call(1, 249, -249),
        ])

    async def test_mission1_arc_stops_at_45_degrees_right(self):
        robot = self.lib.RW(debug=False)

        async def check_heading(reached_target):
            self.pair.move.assert_called_once_with(1, 33, velocity=444)
            self.hub.motion_sensor.tilt_angles.return_value = (-449, 0, 0)
            self.assertFalse(reached_target())
            self.pair.stop.assert_not_called()
            self.hub.motion_sensor.tilt_angles.return_value = (-450, 0, 0)
            self.assertTrue(reached_target())

        self.runloop.until.side_effect = check_heading
        await robot.arcTurn(8.8, 45, velocityPercentage=40)
        self.hub.motion_sensor.reset_yaw.assert_called_once_with(0)
        self.runloop.until.assert_awaited_once()
        self.pair.stop.assert_called_once_with(1)

    async def test_right_menu_calibrates_the_active_sensor(self):
        self.hub.button.RIGHT, self.hub.button.LEFT = 2, 0
        keys = iter([0, 3])  # One step left from A, then Bluetooth.
        current = next(keys)

        class EndSelection(Exception):
            pass

        def pressed(button):
            nonlocal current
            if current is None:
                raise EndSelection
            if button == current:
                current = next(keys, None)
                return True
            return False

        self.hub.button.pressed.side_effect = pressed
        self.lib.color_sensor.reflection.return_value = 28
        robot = self.lib.RW(rightSensorPort=PORT.D, debug=False)
        with self.assertRaises(EndSelection):
            await self.lib.selectMission(robot, (), (COLOR.PURPLE,), calibrate=True)
        self.lib.color_sensor.reflection.assert_called_once_with(PORT.D)
        self.hub.light_matrix.write.assert_called_with("33")
        self.assertEqual(robot.LIGHT_REFLECTIONS["BLACK"], 33)
        self.assertEqual(self.lib.RW().LIGHT_REFLECTIONS["BLACK"], 25)

        self.lib.color_sensor.reflection.side_effect = lambda port: 30 if port == PORT.D else 50
        async def until(predicate):
            self.assertTrue(predicate())
        self.runloop.until.side_effect = until
        self.assertEqual(await robot.moveStraightUntilLine(COLOR.BLACK), PORT.D)


class HubExporterTests(unittest.TestCase):
    def test_repeat_install_writes_only_the_robot_library(self):
        script = (ROBOT_DIR / "library_exporter.py").read_text()
        with TemporaryDirectory() as directory:
            flash = Path(directory)
            hub_os = Mock()
            hub_os.rename.side_effect = lambda src, dest: (flash / src).rename(flash / dest)
            hub_os.listdir.side_effect = lambda path: [file.name for file in flash.iterdir()]
            def open_flash(name, mode):
                return (flash / name).open(mode)
            with patch.dict(sys.modules, os=hub_os):
                for _ in range(2):
                    exec(script, {"open": open_flash, "print": Mock()})
                    self.assertEqual([file.name for file in flash.iterdir()], ["Rockstar_lib.py"])
                    self.assertEqual((flash / "Rockstar_lib.py").read_bytes(),
                                     (ROBOT_DIR / "Rockstar_lib.py").read_bytes())
            hub_os.chdir.assert_called_with("/flash")
