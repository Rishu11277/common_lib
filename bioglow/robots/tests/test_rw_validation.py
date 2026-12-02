from unittest.mock import call, patch

from spike_test_support import HubTestCase


class ValidationTests(HubTestCase):
    async def assertRejected(self, method, args, kwargs, result=None):
        with patch("builtins.print") as output:
            self.assertEqual(await getattr(self.robot, method)(*args, **kwargs), result)
        self.assertTrue(any(str(entry.args[0]).startswith("[Error]") for entry in output.call_args_list))
        self.assertEqual(self.pair.method_calls, [])
        self.assertEqual(self.motor.method_calls, [])
        self.gyro.reset_yaw.assert_not_called()
        self.sensors.reflection.assert_not_called()

    async def test_nonfinite_motion_parameters(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            for method, args, kwargs in [
                ("turn", (value,), {}), ("arcTurn", (value, 45), {}),
                ("moveForward", (value,), {}), ("moveStraightGyro", (1,), {"correctionMultiplier": value}),
                ("moveStraightGyro", (1,), {"brakeStartPercentage": value}),
                ("squareUpOnWall", (value,), {}), ("proportionalTurn", (45,), {"timeout": value}),
            ]:
                with self.subTest(method=method, args=args, kwargs=kwargs):
                    await self.assertRejected(method, args, kwargs)

    async def test_pid_gains_must_be_finite_numbers(self):
        args = (10, self.port.E, 60, self.robot.BLACK_LINE_LEFT_EDGE)
        for gain in ("proportionalCoef", "integralCoef", "derivativeCoef"):
            for value in (float("inf"), float("nan"), "0.1", False):
                with self.subTest(gain=gain, value=value):
                    await self.assertRejected("pidBlackLineFollow", args, {gain: value})

    async def test_acceleration_and_deceleration_validate_resolved_defaults_and_overrides(self):
        line = (self.color.BLACK,)
        pid = (10, self.port.E, 60, self.robot.BLACK_LINE_LEFT_EDGE)
        for method, args in [
            ("moveForward", (1,)), ("moveStraightGyro", (1,)), ("squareUpOnWall", ()),
            ("moveStraightUntilLine", line), ("moveStraightUntilLineGyro", line),
            ("getSecondLightSensorOnLine", line), ("squareUpOnLine", line), ("pidBlackLineFollow", pid),
        ]:
            result = -1 if method.startswith("moveStraightUntilLine") else None
            for value in (0, -1, 10001, 1.0, True):
                with self.subTest(method=method, acceleration=value):
                    await self.assertRejected(method, args, {"acceleration": value}, result)
            if method in ("moveForward", "squareUpOnWall"):
                with self.subTest(method=method, deceleration=0):
                    await self.assertRejected(method, args, {"deceleration": 0})
        self.robot.ACCELERATION = 20000
        await self.assertRejected("moveForward", (1,), {})
        await self.robot.moveForward(10, acceleration=1, deceleration=10000)
        self.assertEqual(self.pair.move_for_degrees.await_args.kwargs["acceleration"], 1)
        self.assertEqual(self.pair.move_for_degrees.await_args.kwargs["deceleration"], 10000)

    async def test_unrepresentable_signed_speed_and_arc_geometry(self):
        for speed in (0.01, -0.01):
            await self.assertRejected("arcTurn", (8.8, 45), {"velocityPercentage": speed})
            await self.assertRejected("moveStraightUntilLine", (self.color.BLACK,), {"velocityPercentage": speed}, -1)
        await self.assertRejected("arcTurn", (1000, 45), {})
        for wheelbase in (0, -8.8, float("nan"), float("inf")):
            with self.subTest(wheelbase=wheelbase):
                self.robot.WHEEL_BASE_IN_CENTIMETERS = wheelbase
                await self.assertRejected("arcTurn", (0, 45), {})
        self.robot.WHEEL_BASE_IN_CENTIMETERS = 8.8
        await self.robot.arcTurn(430, 45, velocityPercentage=-0.1)
        self.pair.move.assert_called_once_with(1, 1, velocity=-1)


class FeedbackSpeedTests(HubTestCase):
    async def test_low_speed_gyro_braking_never_speeds_up(self):
        self.robot.CENTIMETERS = False
        self.gyro.tilt_angles.return_value = (0, 0, 0)
        for direction in (-1, 1):
            with self.subTest(direction=direction):
                self.motor.relative_position.side_effect = [0, 0, direction * 350, direction * 350, direction * 360]
                self.pair.move_tank.reset_mock()
                await self.robot.moveStraightGyro(direction, velocityPercentage=5)
                speed = direction * 55
                self.assertEqual(self.pair.move_tank.call_args_list, [call(1, speed, speed, acceleration=500)] * 2)

    async def test_gyro_distance_and_line_search_cap_the_wheels_independently(self):
        self.robot.WHEEL_MAX_VELOCITY = 660
        self.robot.CENTIMETERS = False
        self.gyro.tilt_angles.return_value = (1800, 0, 0)  # Correction of +630 deg/s.
        self.motor.relative_position.side_effect = [0, 0, 360]
        await self.robot.moveStraightGyro(1, velocityPercentage=100)
        self.sensors.reflection.side_effect = [60, 60, 15]
        await self.robot.moveStraightUntilLineGyro(self.color.BLACK, velocityPercentage=-100)
        self.assertEqual(self.pair.move_tank.call_args_list, [
            call(1, 660, 30, acceleration=500), call(1, -30, -660, acceleration=500),
        ])

    async def test_pid_caps_both_wheels_and_preserves_edge_direction(self):
        self.robot.WHEEL_MAX_VELOCITY = 660
        self.robot.CENTIMETERS = False
        self.sensors.reflection.return_value = 0
        for edge, direction, expected in [
            (self.robot.BLACK_LINE_RIGHT_EDGE, 1, (660, -660)),
            (self.robot.BLACK_LINE_LEFT_EDGE, 1, (-660, 660)),
            (self.robot.BLACK_LINE_RIGHT_EDGE, -1, (-660, 660)),
        ]:
            with self.subTest(edge=edge, direction=direction):
                self.motor.relative_position.side_effect = [0, direction * 360]
                self.pair.move_tank.reset_mock()
                await self.robot.pidBlackLineFollow(direction, self.port.F, 60, edge, proportionalCoef=10)
                self.pair.move_tank.assert_called_once_with(1, *expected, acceleration=500)
