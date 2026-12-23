"""Run the package importer from the repository checkout.

This thin wrapper makes it easy to invoke the package-level importer from the
source tree before the project is installed as a console script. It adjusts
``sys.path`` to include the repository root and then delegates to
``lasermedia.importer.main``.
"""

import importlib
from pathlib import Path
import sys

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))


def main() -> int:
    """Run the package importer entry point.

    Returns:
        The integer exit status returned by :func:`lasermedia.importer.main`.
    """
    importer_main = importlib.import_module("lasermedia.importer").main
    return importer_main()


if __name__ == "__main__":
    raise SystemExit(main())
