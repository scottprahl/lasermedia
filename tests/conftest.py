"""Shared pytest fixtures for the lasermedia test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from lasermedia.catalog import load_legacy_index
from lasermedia.importer import import_legacy_dataset


@pytest.fixture(name="repo_root", scope="session")
def repo_root_path() -> Path:
    """Return the repository root that holds the legacy source data."""
    return Path(__file__).resolve().parents[1]


@pytest.fixture(name="oracle_data_dir", scope="session")
def oracle_data_dir_path(repo_root: Path) -> Path:
    """Return the real Perl-generated data directory used as the test oracle."""
    oracle_dir = repo_root / "perl-lasermedia" / "data"
    if not oracle_dir.exists():
        raise FileNotFoundError(
            f"missing oracle data directory: {oracle_dir}. Run ./makepages.pl first."
        )
    return oracle_dir


@pytest.fixture(name="perl_name_id_by_stem", scope="session")
def perl_name_id_by_stem_fixture(repo_root: Path) -> dict[str, str]:
    """Map each scan stem to the numbered Perl output id used in ``perl-lasermedia``."""
    entries = load_legacy_index(repo_root / "src" / "contents.txt")
    return {
        entry.stem: f"{index:03d}"
        for index, entry in enumerate(entries, start=1)
    }


@pytest.fixture(name="imported_dataset", scope="session")
def imported_dataset_fixture(
    repo_root: Path, tmp_path_factory: pytest.TempPathFactory
) -> dict[str, object]:
    """Import the full legacy dataset once for regression tests."""
    data_dir = tmp_path_factory.mktemp("imported-data")
    catalog = import_legacy_dataset(repo_root / "src" / "contents.txt", data_dir)
    return {
        "catalog": catalog,
        "data_dir": data_dir,
    }
