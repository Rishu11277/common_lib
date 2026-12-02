"""Offline device-command tests for RW. No SPIKE installation is required."""

from unittest.mock import call

from spike_test_support import HubTestCase


class RobotFeatureTests(HubTestCase):
    def setUp(self):
        super().setUp()
        self.robot = self.lib.RW(robot="Pez", leftMotorPort=self.port.C, rightMotorPort=self.port.D,
                                 leftSensorPort=self.port.A, rightSensorPort=self.port.F,
                                 CENTIMETERS=False, debug=False)

    async def test_setup_reset_and_display_on_configured_ports(self):
        self.assertEqual(self.robot.initializeRobot(), {
            "name": "Pez", "mainPortLeft": self.port.C, "mainPortRight": self.port.D,
        })
        self.pair.pair.assert_called_once_with(1, self.port.C, self.port.D)
        self.robot.resetEverything()
        self.gyro.reset_yaw.assert_called_once_with(0)
        self.assertEqual(self.motor.reset_relative_position.call_args_list, [
            call(self.port.C, 0), call(self.port.D, 0),
        ])
        await self.robot.displayMessage(42)
        self.hub.light_matrix.write.assert_called_once_with("42")

    async def test_reverse_gyro_corrects_drift_and_brakes(self):
        position = 0
        positions_after_command = iter([-170, -180])

        def drive(*args, **kwargs):
            nonlocal position
            position = next(positions_after_command)

        self.pair.move_tank.side_effect = drive
        self.motor.relative_position.side_effect = lambda port: position
        self.gyro.tilt_angles.return_value = (-20, 0, 0)  # Two degrees of drift.
        await self.robot.moveStraightGyro(-0.5, velocityPercentage=40, acceleration=38.1)
        self.motor.reset_relative_position.assert_called_once_with(self.port.D, 0)
        self.assertEqual(self.pair.move_tank.call_args_list, [
            call(1, -451, -437, acceleration=700),
            call(1, -118, -104, acceleration=700),
        ])
        self.pair.stop.assert_called_once_with(1)

    async def test_arc_radius_angle_and_reverse_speed(self):
        for radius, degrees, speed, steering, velocity in [
            (0, 45, 20, 100, 222), (4.4, -45, 20, -50, 222),
            (42, 85, -50, 9, -555), (42, -85, -50, -9, -555),
        ]:
            with self.subTest(radius=radius, degrees=degrees, speed=speed):
                async def until(predicate):
                    self.gyro.tilt_angles.return_value = (-10, 0, 0)
                    self.assertFalse(predicate())
                    self.gyro.tilt_angles.return_value = (-10 * degrees, 0, 0)
                    self.assertTrue(predicate())

                self.runloop.until.side_effect = until
                self.pair.reset_mock()
                await self.robot.arcTurn(radius, degrees, speed)
                self.pair.move.assert_called_once_with(1, steering, velocity=velocity)
                self.pair.stop.assert_called_once_with(1)

    async def test_second_sensor_pivots_the_free_wheel(self):
        for color, on_line, boundary, first, wheels in [
            (self.color.BLACK, 24, 25, self.port.A, (0, 277)),
            (self.color.WHITE, 96, 95, self.port.F, (277, 0)),
        ]:
            with self.subTest(color=color, first_sensor=first):
                readings = {self.port.A: boundary, self.port.F: boundary}
                readings[first] = on_line
                self.sensors.reflection.side_effect = readings.__getitem__

                async def until(predicate):
                    self.assertFalse(predicate())  # Exactly at the threshold.
                    readings[self.port.F if first == self.port.A else self.port.A] = on_line
                    self.assertTrue(predicate())

                self.runloop.until.side_effect = until
                self.pair.reset_mock()
                await self.robot.getSecondLightSensorOnLine(color)
                self.pair.move_tank.assert_called_once_with(1, *wheels, acceleration=500)
                self.pair.stop.assert_called_once_with(1)

    async def test_line_square_stops_each_wheel_as_its_sensor_crosses(self):
        readings = {self.port.A: iter([24, 24, 24]), self.port.F: iter([25, 60, 24, 24])}
        self.sensors.reflection.side_effect = lambda port: next(readings[port], 24)
        await self.robot.squareUpOnLine(self.color.BLACK, velocityPercentage=-15)
        self.assertEqual(self.motor.method_calls, [
            call.run(self.port.C, 166, acceleration=500), call.run(self.port.D, -166, acceleration=500),
            call.stop(self.port.C), call.stop(self.port.D),
        ])

    async def test_pid_uses_all_three_gains_on_each_edge_in_both_directions(self):
        for direction in (1, -1):
            for edge in (self.robot.BLACK_LINE_RIGHT_EDGE, self.robot.BLACK_LINE_LEFT_EDGE):
                with self.subTest(direction=direction, edge=edge):
                    positions = iter([20, 40, 60])
                    position = 0

                    def drive(*args, **kwargs):
                        nonlocal position
                        position = next(positions) * direction

                    self.pair.reset_mock()
                    self.pair.move_tank.side_effect = drive
                    self.motor.relative_position.side_effect = lambda port: position
                    self.sensors.reflection.side_effect = lambda port: (30, 40, 60, 60)[abs(position) // 20]
                    await self.robot.pidBlackLineFollow(
                        direction * 0.15, self.port.F, 50, edge, proportionalCoef=0.1,
                        integralCoef=0.05, derivativeCoef=0.2, velocityPercentage=20, acceleration=24.5,
                    )
                    speeds = [(299, 144), (227, 216), (177, 266)]
                    if edge == self.robot.BLACK_LINE_LEFT_EDGE:
                        speeds = [(right, left) for left, right in speeds]
                    self.assertEqual(self.pair.move_tank.call_args_list, [
                        call(1, left * direction, right * direction, acceleration=450) for left, right in speeds
                    ])
                    self.pair.stop.assert_called_once_with(1)

    async def test_wall_uses_milliseconds_and_preserves_velocity_sign(self):
        await self.robot.squareUpOnWall()
        await self.robot.squareUpOnWall(0.3, -25, acceleration=32.65, deceleration=38.1)
        self.assertEqual(self.pair.move_for_time.await_args_list, [
            call(1, 1000, 0, velocity=1110, stop="brake", acceleration=1000, deceleration=1000),
            call(1, 300, 0, velocity=-277, stop="brake", acceleration=600, deceleration=700),
        ])

    async def test_custom_wheel_uses_physical_rates_in_both_distance_modes(self):
        for centimeters, distance in ((True, 36), (False, 1)):
            with self.subTest(centimeters=centimeters):
                robot = self.lib.RW(acceleration=4.64, deceleration=8.75, CENTIMETERS=centimeters, debug=False)
                robot.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS = 36  # 10 encoder degrees per cm.
                await robot.moveForward(distance)
                self.pair.move_for_degrees.assert_awaited_with(
                    1, 360, 0, velocity=277, stop=self.motor.BRAKE, acceleration=46, deceleration=88,
                )
                settings = self.pair.move_for_degrees.await_args.kwargs
                self.assertIs(type(settings["acceleration"]), int)
                self.assertIs(type(settings["deceleration"]), int)

        self.robot.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS = 36
        await self.robot.moveForward(1)
        self.pair.move_for_degrees.assert_awaited_with(
            1, 360, 0, velocity=277, stop=self.motor.BRAKE, acceleration=273, deceleration=545,
        )
        await self.robot.squareUpOnWall()
        self.pair.move_for_time.assert_awaited_once_with(
            1, 1000, 0, velocity=1110, stop=self.motor.BRAKE, acceleration=545, deceleration=545,
        )

    async def test_line_motions_convert_rates_for_all_motor_commands(self):
        self.robot.WHEEL_CIRCUMFERENCE_IN_CENTIMETERS = 36
        self.sensors.reflection.return_value = 12
        async def until(predicate):
            self.assertTrue(predicate())
        self.runloop.until.side_effect = until
        await self.robot.moveStraightUntilLine(self.color.BLACK, acceleration=20.02)
        self.pair.move.assert_called_once_with(1, 0, velocity=277, acceleration=200)

        await self.robot.getSecondLightSensorOnLine(self.color.BLACK, acceleration=24.39)
        self.pair.move_tank.assert_called_once_with(1, 0, 277, acceleration=244)
        self.pair.move_tank.reset_mock()
        await self.robot.squareUpOnLine(self.color.BLACK, acceleration=17.89)
        self.assertEqual(self.motor.run.call_args_list, [
            call(self.port.C, -166, acceleration=179), call(self.port.D, 166, acceleration=179),
        ])

        # Two control updates before the left sensor reaches black.
        self.gyro.tilt_angles.return_value = (0, 0, 0)
        self.sensors.reflection.side_effect = [60, 60, 60, 60, 12]
        await self.robot.moveStraightUntilLineGyro(self.color.BLACK, acceleration=14.61)
        self.assertEqual(self.pair.move_tank.call_args_list, [call(1, 277, 277, acceleration=146)] * 2)
