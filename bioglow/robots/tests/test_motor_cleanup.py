"""Drive cleanup and sensor capture on a simulated SPIKE hub."""
import asyncio
from unittest.mock import call

from spike_test_support import HubTestCase


class MotorCleanupTests(HubTestCase):
    async def test_cancel_active_movement(self):
        # Interrupt after the wheel command has been issued and the task is waiting.
        for method, args, wait, started in (
            ("turn", (45,), self.runloop.until, self.pair.move_tank),
            ("arcTurn", (8.8, 45), self.runloop.until, self.pair.move),
            ("moveStraightUntilLine", (self.color.BLACK,), self.runloop.until, self.pair.move),
            ("getSecondLightSensorOnLine", (self.color.WHITE,), self.runloop.until, self.pair.move_tank),
            ("moveForward", (20,), self.pair.move_for_degrees, self.pair.move_for_degrees),
            ("squareUpOnWall", (), self.pair.move_for_time, self.pair.move_for_time),
        ):
            with self.subTest(method=method):
                self.pair.reset_mock()
                self.sensors.reflection.return_value = 100
                waiting = asyncio.Event()

                async def suspend(*args, **kwargs):
                    waiting.set()
                    await asyncio.Future()

                wait.side_effect = suspend
                task = asyncio.create_task(getattr(self.robot, method)(*args))
                try:
                    await asyncio.wait_for(waiting.wait(), timeout=1)
                    started.assert_called_once()
                finally:
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await task
                self.pair.stop.assert_called_once_with(self.pair.PAIR_1)
                wait.side_effect = None

    async def test_feedback_failure_stops_moving_wheels(self):
        for method, args in (
            ("moveStraightGyro", (20,)), ("proportionalTurn", (45,)),
            ("moveStraightUntilLineGyro", (self.color.BLACK,)),
            ("pidBlackLineFollow", (20, self.port.E, 60, self.robot.BLACK_LINE_LEFT_EDGE)),
        ):
            with self.subTest(method=method):
                self.pair.reset_mock()
                self.motor.relative_position.return_value = 0
                self.gyro.tilt_angles.return_value = (0, 0, 0)
                self.sensors.reflection.return_value = 60
                def fail_next_read(*args, **kwargs):
                    self.motor.relative_position.side_effect = OSError("encoder disconnected")
                    self.gyro.tilt_angles.side_effect = OSError("gyro disconnected")
                    self.sensors.reflection.side_effect = OSError("sensor disconnected")
                self.pair.move_tank.side_effect = fail_next_read
                with self.assertRaisesRegex(OSError, "disconnected"):
                    await getattr(self.robot, method)(*args)
                self.pair.move_tank.assert_called_once()
                self.pair.stop.assert_called_once_with(self.pair.PAIR_1)
                self.motor.relative_position.side_effect = None
                self.gyro.tilt_angles.side_effect = None
                self.sensors.reflection.side_effect = None

    async def test_finite_commands_keep_firmware_braking_on_success(self):
        await self.robot.moveForward(20)
        await self.robot.squareUpOnWall()
        self.pair.move_for_degrees.assert_awaited_once()
        self.pair.move_for_time.assert_awaited_once()
        self.pair.stop.assert_not_called()

    async def test_pair_stops_when_firmware_raises_during_command(self):
        for move, args, command in (
            (self.robot.turn, (45,), self.pair.move_tank),
            (self.robot.arcTurn, (8.8, 45), self.pair.move),
            (self.robot.moveForward, (20,), self.pair.move_for_degrees),
            (self.robot.squareUpOnWall, (), self.pair.move_for_time),
        ):
            with self.subTest(method=move.__name__):
                self.pair.stop.reset_mock()
                command.side_effect = OSError("motor disconnected")
                with self.assertRaisesRegex(OSError, "motor disconnected"):
                    await move(*args)
                self.pair.stop.assert_called_once_with(self.pair.PAIR_1)
                command.side_effect = None

    async def test_firmware_reports_failure_without_raising(self):
        for move, args, command in (
            (self.robot.moveForward, (20,), self.pair.move_for_degrees),
            (self.robot.squareUpOnWall, (), self.pair.move_for_time),
        ):
            for status in (self.motor.ERROR, self.motor.DISCONNECTED, self.motor.CANCELED):
                with self.subTest(method=move.__name__, status=status):
                    self.pair.stop.reset_mock()
                    command.return_value = status
                    with self.assertRaises(RuntimeError if status == self.motor.CANCELED else OSError):
                        await move(*args)
                    if status == self.motor.CANCELED:
                        self.pair.stop.assert_not_called()
                    else:
                        self.pair.stop.assert_called_once_with(1)

        # A drive into the wall may stall as part of a successful alignment.
        self.pair.move_for_time.return_value = self.motor.STALLED
        await self.robot.squareUpOnWall()

    async def test_feedback_loops_allow_cancellation_between_samples(self):
        for method, args in (
            (self.robot.moveStraightGyro, (20,)), (self.robot.proportionalTurn, (45,)),
            (self.robot.squareUpOnLine, (self.color.BLACK,)),
            (self.robot.pidBlackLineFollow, (20, self.port.E, 50, self.robot.BLACK_LINE_RIGHT_EDGE)),
        ):
            with self.subTest(method=method.__name__):
                self.gyro.tilt_angles.return_value = (0, 0, 0)
                self.motor.relative_position.return_value = 0
                self.sensors.reflection.return_value = 60
                self.pair.stop.reset_mock()
                self.motor.stop.reset_mock()
                async def interrupt_feedback(delay):
                    if delay == 0:
                        raise asyncio.CancelledError
                self.runloop.sleep_ms.side_effect = interrupt_feedback
                with self.assertRaises(asyncio.CancelledError):
                    await method(*args)
                if method == self.robot.squareUpOnLine:
                    self.assertEqual(self.motor.stop.call_args_list, [call(self.port.A), call(self.port.B)])
                else:
                    self.pair.stop.assert_called_once_with(1)

    async def test_line_squaring_cleans_up_both_wheels_on_partial_start(self):
        self.motor.run.side_effect = [None, OSError("right motor disconnected")]
        with self.assertRaisesRegex(OSError, "right motor disconnected"):
            await self.robot.squareUpOnLine(self.color.BLACK)
        self.assertEqual(self.motor.stop.call_args_list, [call(self.port.A), call(self.port.B)])

    async def test_line_squaring_attempts_right_stop_even_when_left_stop_fails(self):
        self.sensors.reflection.side_effect = OSError("sensor disconnected")
        self.motor.stop.side_effect = [OSError("left stop failed"), None]
        with self.assertRaises(OSError):
            await self.robot.squareUpOnLine(self.color.BLACK)
        self.assertEqual(self.motor.stop.call_args_list, [call(self.port.A), call(self.port.B)])

    async def test_quiet_moves_skip_post_stop_sensor_reads(self):
        async def at_target(predicate):
            self.assertTrue(predicate())
        self.runloop.until.side_effect = at_target
        for move, args in ((self.robot.turn, (45,)), (self.robot.arcTurn, (8.8, 45))):
            with self.subTest(method=move.__name__):
                self.gyro.tilt_angles.side_effect = [(-450, 0, 0)]
                await move(*args)

        self.gyro.tilt_angles.side_effect = [(0, 0, 0)]
        self.motor.relative_position.side_effect = [0, 0, 1000]
        await self.robot.moveStraightGyro(20)

        self.motor.relative_position.side_effect = [0, 1000]
        self.sensors.reflection.side_effect = [60]
        await self.robot.pidBlackLineFollow(20, self.port.E, 60, self.robot.BLACK_LINE_LEFT_EDGE)

        self.sensors.reflection.side_effect = [10, 10]
        await self.robot.squareUpOnLine(self.color.BLACK)

    async def test_line_search_returns_port_from_the_triggering_sample(self):
        async def wait_until(predicate):
            for _ in range(2):
                if predicate():
                    return
            self.fail("missed a triggering sample")
        self.runloop.until.side_effect = wait_until
        self.gyro.tilt_angles.return_value = (0, 0, 0)
        # A single pass over black. Further reflection reads would see white again.
        for method in (self.robot.moveStraightUntilLine, self.robot.moveStraightUntilLineGyro):
            for both, samples, expected in (
                (False, [10], self.port.A),
                (False, [100, 10], self.port.B),
                (True, [10, 100, 10, 10], self.port.A),
            ):
                with self.subTest(method=method.__name__, both=both, expected=expected):
                    self.sensors.reflection.side_effect = samples
                    port = await method(self.color.BLACK, bothSensorsOnLine=both,
                                        leftLightSensorPort=self.port.A, rightLightSensorPort=self.port.B)
                    self.assertEqual(port, expected)
