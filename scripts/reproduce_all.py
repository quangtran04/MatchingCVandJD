"""Run regression tests, lint and the complete experiment pipeline in order."""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    ruff = ([sys.executable, "-m", "ruff"] if importlib.util.find_spec("ruff")
            else [shutil.which("ruff") or "ruff"])
    commands = [[sys.executable, "-m", "pytest", "-q"],
                [*ruff, "check", "app", "scripts", "tests", "labeling_kit"],
                [sys.executable, "-m", "scripts.reproduce", *sys.argv[1:]]]
    for command in commands:
        print("Running:", " ".join(command), flush=True)
        result = subprocess.run(command, cwd=root, check=False)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
