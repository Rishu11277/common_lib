"""Build and run the generated SPIKE installer offline."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


ROBOT_DIR = Path(__file__).resolve().parents[1]


class BuildExporterTests(unittest.TestCase):
    def test_rebuilding_installs_exact_bytes_from_the_adjacent_source(self):
        original = b"class RW:\n    label = 'first version'\n"
        edited = ("# Both delimiters: ''' and \"\"\"\r\n"
                  "class RW:\r\n    label = 'Crème brûlée ⚙'").encode("utf-8")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            checkout = root / "robot source"
            flash = root / "flash"
            checkout.mkdir()
            flash.mkdir()
            builder = checkout / "build_exporter.py"
            shutil.copyfile(ROBOT_DIR / builder.name, builder)

            def build():
                result = subprocess.run([sys.executable, "-B", str(builder)], cwd=root,
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                return (checkout / "library_exporter.py").read_bytes()

            hub_directory = Path("/")

            def chdir(directory):
                nonlocal hub_directory
                self.assertEqual(directory, "/flash")
                hub_directory = Path(directory)

            def flash_path(filename):
                path = hub_directory / filename
                self.assertEqual(path.parent, Path("/flash"))
                return flash / path.name

            hub_os = Mock()
            hub_os.chdir.side_effect = chdir
            hub_os.listdir.side_effect = lambda path: [file.name for file in flash.iterdir()]
            hub_os.rename.side_effect = lambda src, dst: flash_path(src).rename(flash_path(dst))
            hub_os.remove.side_effect = lambda name: flash_path(name).unlink()

            def open_flash(filename, mode):
                return flash_path(filename).open(mode)

            previous = None
            for source in (original, edited):
                with self.subTest(source_bytes=len(source)):
                    (checkout / "Rockstar_lib.py").write_bytes(source)
                    installer = build()
                    self.assertEqual(build(), installer, "Unchanged source must rebuild identically")
                    self.assertNotEqual(installer, previous)
                    previous = installer
                    with patch.dict(sys.modules, os=hub_os):
                        exec(compile(installer, "<hub exporter>", "exec"),
                             {"__name__": "__main__", "open": open_flash, "print": Mock()})
                    self.assertEqual((flash / "Rockstar_lib.py").read_bytes(), source)
                    self.assertEqual([file.name for file in flash.iterdir()], ["Rockstar_lib.py"])
