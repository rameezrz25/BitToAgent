"""Tests for the installed command-line entry point."""

import subprocess
import sys
import sysconfig
from pathlib import Path


def test_hello_command() -> None:
    scripts = Path(sysconfig.get_path("scripts"))
    command = scripts / ("bittoagent.exe" if sys.platform == "win32" else "bittoagent")
    result = subprocess.run([str(command), "hello"], capture_output=True, text=True, check=False)

    assert result.returncode == 0
    assert result.stdout.strip() == "Hello from BitToAgent!"
    assert result.stderr == ""
