"""Generate the SPIKE hub installer from the robot library beside this script."""

from pathlib import Path
from tempfile import NamedTemporaryFile


ROBOT_DIR = Path(__file__).resolve().parent
LIBRARY = ROBOT_DIR / "Rockstar_lib.py"

INSTALLER = """# Generated from Rockstar_lib.py by build_exporter.py. GitHub Actions keeps this file in sync.
import os


def exportLibrary(filename, source):
    if isinstance(source, str):
        source = source.encode("utf-8")
    staged = filename + ".tmp"
    try:
        with open(staged, "wb") as output:
            if output.write(source) != len(source):
                raise OSError("Incomplete write to " + staged)
        os.rename(staged, filename)
    except OSError:
        try:
            os.remove(staged)
        except OSError:
            pass
        raise
    print("Installed", filename)


def readLibrary(filename="Rockstar_lib.py"):
    with open(filename) as library:
        print(library.read())


def deleteLibrary(filename="Rockstar_lib.py"):
    if filename in os.listdir("/flash"):
        os.remove(filename)


def readDirectory():
    print("Directory contents:", os.listdir("/flash"))


os.chdir("/flash")
"""


def source_literal(source):
    # Show ordinary Python source verbatim while keeping every byte of other inputs.
    if source.isascii() and source.endswith(b"\n") and b"\r" not in source and b"\0" not in source:
        text = source.decode("ascii")
        for delimiter in ("'''", '"""'):
            if delimiter not in text:
                return "rb" + delimiter + text + delimiter
    return repr(source)


def build():
    literal = source_literal(LIBRARY.read_bytes())
    installer = f"{INSTALLER}\nexportLibrary({LIBRARY.name!r}, {literal})\n\nreadDirectory()\n"
    content = installer.encode("utf-8")
    output = ROBOT_DIR / "library_exporter.py"
    if output.is_file() and output.read_bytes() == content:
        return

    staged = NamedTemporaryFile(dir=ROBOT_DIR, prefix=".library_exporter-", delete=False)
    staged_path = Path(staged.name)
    try:
        with staged:
            staged.write(content)
        if output.is_file():
            staged_path.chmod(output.stat().st_mode)
        staged_path.replace(output)
    finally:
        staged_path.unlink(missing_ok=True)


if __name__ == "__main__":
    build()
