from unittest.mock import call

from spike_test_support import HubTestCase


class ReflectionCalibrationTests(HubTestCase):
    def test_reading_uses_the_configured_or_requested_port(self):
        robot = self.lib.RW(rightSensorPort=self.port.D)
        self.sensors.reflection.side_effect = [28, 70]
        self.assertEqual(robot.readReflection(), 28)
        self.assertEqual(robot.readReflection(self.port.A), 70)
        self.assertEqual(self.sensors.reflection.call_args_list, [call(self.port.D), call(self.port.A)])
        self.assertEqual(robot.LIGHT_REFLECTIONS, {"BLACK": 25, "WHITE": 95})

    def test_recalibration_replaces_only_this_robots_black_threshold(self):
        robot = self.lib.RW()
        other = self.lib.RW()
        self.sensors.reflection.side_effect = [28, 15]
        self.assertEqual(robot.calibrateBlackLine(), 33)
        self.assertEqual(robot.LIGHT_REFLECTIONS["BLACK"], 33)
        self.assertEqual(robot.calibrateBlackLine(self.port.A), 20)
        self.assertEqual(self.sensors.reflection.call_args_list, [call(self.port.F), call(self.port.A)])
        self.assertEqual(robot.LIGHT_REFLECTIONS, {"BLACK": 20, "WHITE": 95})
        self.assertEqual(other.LIGHT_REFLECTIONS["BLACK"], 25)
        self.assertEqual(self.lib.RW.LIGHT_REFLECTIONS["BLACK"], 25)

    def test_manual_adjustment_preserves_class_and_other_robot_settings(self):
        self.lib.RW.LIGHT_REFLECTIONS["BLACK"] = 18
        robot = self.lib.RW()
        other = self.lib.RW()
        robot.LIGHT_REFLECTIONS["BLACK"] = 36
        self.assertEqual(other.LIGHT_REFLECTIONS["BLACK"], 18)
        self.assertEqual(self.lib.RW.LIGHT_REFLECTIONS["BLACK"], 18)
