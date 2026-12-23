"""Helpers for running packaging checks against a temporary project snapshot.

Some packaging tools expect to run inside a clean Git checkout. This module
copies the current ``lasermedia`` project into a temporary directory, creates a
minimal Git repository there, and runs a requested command inside that
snapshot. The approach keeps packaging checks stable even when the outer
workspace contains unrelated or untracked files.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIRS = [
    ".github",
    "docs",
    "lasermedia",
    "scripts",
    "tests",
]
PROJECT_FILES = [
    ".gitignore",
    ".readthedocs.yaml",
    "CITATION.cff",
    "MANIFEST.in",
    "Makefile",
    "README.rst",
    "pyproject.toml",
]
IGNORE_NAMES = shutil.ignore_patterns(
    "__pycache__",
    ".pytest_cache",
    ".pylint.d",
    ".ruff_cache",
    ".uv-cache",
    ".venv",
    "*.egg-info",
    "*.pyc",
    "*.pyo",
)


def copy_project(snapshot_root: Path) -> None:
    """Copy the current project tree into a temporary snapshot directory.

    Args:
        snapshot_root: Empty directory that will receive a copy of the project
            files and directories listed in ``PROJECT_DIRS`` and
            ``PROJECT_FILES``.
    """
    for relative in PROJECT_DIRS:
        source = PROJECT_ROOT / relative
        if source.exists():
            shutil.copytree(source, snapshot_root / relative, ignore=IGNORE_NAMES)

    for relative in PROJECT_FILES:
        source = PROJECT_ROOT / relative
        if source.exists():
            destination = snapshot_root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)


def run_in_project_snapshot(prefix: str, command: list[str]) -> int:
    """Create a Git snapshot of the project and run one command in it.

    Args:
        prefix: Prefix used when creating the temporary directory name.
        command: Command to execute inside the temporary snapshot repository.

    Returns:
        The exit status returned by the subprocess command.
    """
    with tempfile.TemporaryDirectory(prefix=prefix) as temp_dir:
        snapshot_root = Path(temp_dir)
        copy_project(snapshot_root)
        subprocess.run(("git", "init", "-q"), cwd=snapshot_root, check=True)
        subprocess.run(("git", "add", "-A"), cwd=snapshot_root, check=True)
        result = subprocess.run(command, cwd=snapshot_root, check=False)
        return result.returncode
