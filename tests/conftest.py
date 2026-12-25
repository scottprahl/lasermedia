"""Shared pytest fixtures for the lasermedia test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from lasermedia.importer import import_legacy_dataset


@pytest.fixture(name="repo_root", scope="session")
def repo_root_path() -> Path:
    """Return the repository root that holds the legacy source data."""
    return Path(__file__).resolve().parents[1]


@pytest.fixture(name="oracle_data_dir", scope="session")
def oracle_data_dir_path() -> Path:
    """Return the directory with two of the files made by makepages.pl."""
    return Path(__file__).resolve().parent / "data"


@pytest.fixture(name="imported_dataset", scope="session")
def imported_dataset_fixture(repo_root: Path, tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    """Import the full legacy dataset once for regression tests."""
    data_dir = tmp_path_factory.mktemp("imported-data")
    catalog = import_legacy_dataset(repo_root / "data" / "contents.txt", data_dir)
    return {
        "catalog": catalog,
        "data_dir": data_dir,
    }
