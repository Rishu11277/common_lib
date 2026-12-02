"""Isolated SPIKE hardware stand-ins for the robot library and mission programs."""

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch


ROBOT_DIR = Path(__file__).resolve().parents[1]
PORT = SimpleNamespace(**dict(zip("ABCDEF", range(6))))
COLOR = SimpleNamespace(**{name: i for i, name in enumerate(
    ("BLACK", "WHITE", "GREEN", "AZURE", "ORANGE", "MAGENTA", "YELLOW", "PURPLE")
)})


class HubTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.port, self.color = PORT, COLOR
        self.hub = Mock(port=PORT)
        self.gyro = self.hub.motion_sensor
        self.motor = Mock(BRAKE="brake", READY=0, STALLED=2, CANCELED=3, ERROR=4, DISCONNECTED=5)
        self.pair = Mock(PAIR_1=1, move_for_degrees=AsyncMock(return_value=self.motor.READY),
                         move_for_time=AsyncMock(return_value=self.motor.READY))
        self.sensors = Mock()
        self.runloop = Mock(run=lambda coroutine: coroutine.close(), until=AsyncMock(), sleep_ms=AsyncMock())
        self.clock = Mock(ticks_ms=lambda: 0, ticks_diff=lambda end, start: end - start)
        self.modules = dict(hub=self.hub, motor=self.motor, motor_pair=self.pair, color=COLOR,
                            color_sensor=self.sensors, runloop=self.runloop)
        self.lib = self.load_program("Rockstar_lib")
        self.modules["Rockstar_lib"] = self.lib
        self.robot = self.lib.RW(debug=False)

    def load_program(self, name):
        spec = importlib.util.spec_from_file_location(name, ROBOT_DIR / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, self.modules):
            spec.loader.exec_module(module)
        module.time = self.clock
        return module
