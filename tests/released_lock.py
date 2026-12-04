"""Test-only stand-in for the upstream lock, so that tests can boot the production profile.

The product reads one fixed lock file. conftest.py writes a released stand-in
into the temporary test directory. Importing this module before src.app points
the app at it; a test subprocess that boots the production profile imports it too.
"""

import os
from pathlib import Path

from src.clinic import startup

startup.UPSTREAM_LOCK = Path(os.environ["PYTEST_UPSTREAM_LOCK"])
