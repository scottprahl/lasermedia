"""Run ``check-manifest`` against a temporary snapshot of the project.

This wrapper delegates to :mod:`scripts.project_snapshot` so that
``check-manifest`` sees a clean, minimal Git repository containing only the
``lasermedia`` project files.
"""

from __future__ import annotations

import sys

from project_snapshot import run_in_project_snapshot


def main() -> int:
    """Create a temporary Git snapshot and run ``check-manifest`` there.

    Returns:
        The exit status returned by the ``check-manifest`` subprocess.
    """
    return run_in_project_snapshot(
        "lasermedia-manifest-",
        [sys.executable, "-m", "check_manifest", "--no-build-isolation"],
    )


if __name__ == "__main__":
    raise SystemExit(main())
