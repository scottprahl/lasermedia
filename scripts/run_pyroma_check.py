"""Run ``pyroma`` against a temporary snapshot of the project.

This wrapper delegates to :mod:`scripts.project_snapshot` so that ``pyroma``
inspects a clean, minimal Git repository containing only the files that belong
to the ``lasermedia`` package.
"""

from __future__ import annotations

import sys

from project_snapshot import run_in_project_snapshot


def main() -> int:
    """Create a temporary Git snapshot and run ``pyroma`` there.

    Returns:
        The exit status returned by the ``pyroma`` subprocess.
    """
    return run_in_project_snapshot(
        "lasermedia-pyroma-",
        [sys.executable, "-m", "pyroma", "-d", "--skip-tests", "CheckManifest", "."],
    )


if __name__ == "__main__":
    raise SystemExit(main())
