"""Root conftest for 03-vertical-slice.

Registers shared fixtures via `pytest_plugins` so every domain slice under `modules/`
consumes common authentication and navigation infrastructure without cross-slice coupling.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure `03-vertical-slice/` is on sys.path even if pytest is invoked from the monorepo root.
_SUBPROJECT_ROOT = Path(__file__).resolve().parent
if str(_SUBPROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUBPROJECT_ROOT))

pytest_plugins = [
    "shared.fixtures.auth_fixtures",
]
