"""Pytest coverage for the importer and public package scaffold."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from lasermedia import __version__
from lasermedia.absorption import Absorber
from lasermedia.catalog import ABSORPTION_KIND, Catalog, load_legacy_index
from lasermedia.fluorescence import Fluorophore
from lasermedia.importer import import_legacy_dataset
from lasermedia.material import Material


def test_package_version_is_set() -> None:
    """The new package should expose version metadata."""
    assert __version__ == "0.1.0"


def test_load_legacy_index_reads_expected_entry_count(repo_root: Path) -> None:
    """The importer should see the full legacy contents index."""
    entries = load_legacy_index(repo_root / "src" / "contents.txt")
    assert len(entries) == 91
    assert entries[0].stem == "CEGDLF1"
    assert entries[0].material == "Ce:GdLiF4"


def test_importer_writes_catalog_and_csv_files(repo_root: Path, tmp_path: Path) -> None:
    """Importing should create packaged CSV files plus the catalog JSON."""
    catalog = import_legacy_dataset(
        repo_root / "src" / "contents.txt", tmp_path / "data"
    )

    assert len(catalog["scans"]) == 91
    assert len(catalog["materials"]) == 22
    assert catalog["scans"]["NDYAG"]["kind"] == "absorption"
    assert catalog["scans"]["CEYLF1"]["kind"] == "fluorescence"
    assert (tmp_path / "data" / "catalog.json").exists()
    assert (tmp_path / "data" / "NDYAG.abs.csv").exists()
    assert (tmp_path / "data" / "CEYLF1.fluor.csv").exists()


def test_importer_preserves_absorption_header_metadata(
    repo_root: Path, tmp_path: Path
) -> None:
    """Absorption scans should retain the key Perl header metadata."""
    catalog = import_legacy_dataset(
        repo_root / "src" / "contents.txt", tmp_path / "data"
    )

    header = catalog["scans"]["NDYAG"]["header"]
    assert header["experiment_date"] == "22 January 1988"
    assert header["recorded_date"] == "28 January 1988"
    assert header["detector_code"] == "S1"
    assert header["detector"] == "phototube"
    assert header["incident_polarization"] == "unpolarized"
    assert header["sample_alignment"] == "unknown"
    assert header["thickness_mm"] == 1.8


def test_importer_preserves_fluorescence_header_metadata(
    repo_root: Path, tmp_path: Path
) -> None:
    """Fluorescence scans should retain their detector and polarization metadata."""
    catalog = import_legacy_dataset(
        repo_root / "src" / "contents.txt", tmp_path / "data"
    )

    header = catalog["scans"]["CEYLF1"]["header"]
    assert header["experiment_date"] == "15 August 1994"
    assert header["recorded_date"] == "6 April 1995"
    assert header["detector"] == "unknown"
    assert header["incident_polarization"] == "unpolarized"
    assert header["sample_alignment"] == "unknown"
    assert header["thickness_mm"] == 9.99


def test_catalog_header_method_returns_copy() -> None:
    """Catalog should expose scan headers without raw dict access."""
    payload = {
        "materials": {
            "nd:y3al5o12": {
                "display_name": "Nd:Y3Al5O12",
                "default_absorption": "NDYAG",
                "default_fluorescence": None,
                "default_excitation": None,
                "scans": ["NDYAG"],
            }
        },
        "scans": {
            "NDYAG": {
                "scan_id": "NDYAG",
                "kind": "absorption",
                "header": {"detector": "phototube"},
            }
        },
    }

    catalog = Catalog(payload)
    header = catalog.header("Nd:Y3Al5O12", ABSORPTION_KIND)
    header["detector"] = "changed"

    assert catalog.header("Nd:Y3Al5O12", ABSORPTION_KIND)["detector"] == "phototube"


def test_absorber_header_method_returns_header_data() -> None:
    """Absorber should expose the parsed source header through a public method."""
    with (
        patch(
            "lasermedia.absorption.load_packaged_catalog",
            return_value={
                "materials": {
                    "nd:y3al5o12": {
                        "display_name": "Nd:Y3Al5O12",
                        "default_absorption": "NDYAG",
                        "default_fluorescence": None,
                        "default_excitation": None,
                        "scans": ["NDYAG"],
                    }
                },
                "scans": {
                    "NDYAG": {
                        "scan_id": "NDYAG",
                        "material_name": "Nd:Y3Al5O12",
                        "kind": "absorption",
                        "data_file": "NDYAG.abs.csv",
                        "header": {"detector": "phototube", "thickness_mm": 1.8},
                    }
                },
            },
        ),
        patch(
            "lasermedia.absorption.load_series",
            return_value=([300.0, 400.0], [1.0, 2.0]),
        ),
    ):
        absorber = Absorber("Nd:Y3Al5O12")

    assert absorber.header()["detector"] == "phototube"
    assert absorber.header()["thickness_mm"] == 1.8


def test_fluorophore_header_method_returns_header_data() -> None:
    """Fluorophore should expose the parsed source header through a public method."""
    with (
        patch(
            "lasermedia.fluorescence.load_packaged_catalog",
            return_value={
                "materials": {
                    "ce:liyf4": {
                        "display_name": "Ce:LiYF4",
                        "default_absorption": None,
                        "default_fluorescence": "CEYLF1",
                        "default_excitation": None,
                        "scans": ["CEYLF1"],
                    }
                },
                "scans": {
                    "CEYLF1": {
                        "scan_id": "CEYLF1",
                        "material_name": "Ce:LiYF4",
                        "kind": "fluorescence",
                        "data_file": "CEYLF1.fluor.csv",
                        "header": {"incident_polarization": "unpolarized"},
                    }
                },
            },
        ),
        patch(
            "lasermedia.fluorescence.load_series",
            return_value=([280.0, 300.0], [0.1, 0.2]),
        ),
    ):
        fluorophore = Fluorophore("Ce:LiYF4")

    assert fluorophore.header()["incident_polarization"] == "unpolarized"


def test_material_groups_absorption_and_fluorescence_scans() -> None:
    """Material should group scan ids and expose grouped metadata."""
    payload = {
        "materials": {
            "nd:y3al5o12": {
                "display_name": "Nd:Y3Al5O12",
                "default_absorption": "NDYAG1",
                "default_fluorescence": "NDYLF1",
                "default_excitation": None,
                "scans": ["NDYAG1", "NDYAG2", "NDYLF1"],
            }
        },
        "scans": {
            "NDYAG1": {
                "scan_id": "NDYAG1",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "absorption",
                "data_file": "NDYAG1.abs.csv",
                "header": {"detector": "phototube"},
            },
            "NDYAG2": {
                "scan_id": "NDYAG2",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "absorption",
                "data_file": "NDYAG2.abs.csv",
                "header": {"detector": "silicon photodiode"},
            },
            "NDYLF1": {
                "scan_id": "NDYLF1",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "fluorescence",
                "data_file": "NDYLF1.fluor.csv",
                "header": {"incident_polarization": "unpolarized"},
            },
        },
    }

    with (
        patch(
            "lasermedia.absorption.load_series",
            return_value=([300.0, 400.0], [1.0, 2.0]),
        ),
        patch(
            "lasermedia.fluorescence.load_series",
            return_value=([900.0, 950.0], [0.4, 1.0]),
        ),
    ):
        material = Material("Nd:Y3Al5O12", catalog=payload)
        grouped = material.metadata()
        absorber = material.absorption()
        absorbers = material.absorptions()
        fluorophore = material.fluorescence()

    assert material.name == "Nd:Y3Al5O12"
    assert grouped["absorption_scans"] == ["NDYAG1", "NDYAG2"]
    assert grouped["fluorescence_scans"] == ["NDYLF1"]
    assert material.scan_ids() == ["NDYAG1", "NDYAG2", "NDYLF1"]
    assert material.headers()["NDYAG1"]["detector"] == "phototube"
    assert material.header("absorption")["detector"] == "phototube"
    assert absorber.scan_id == "NDYAG1"
    assert [scan.scan_id for scan in absorbers] == ["NDYAG1", "NDYAG2"]
    assert fluorophore.scan_id == "NDYLF1"


def test_material_rejects_scan_from_another_material() -> None:
    """Material should not allow a scan id that belongs to a different material."""
    payload = {
        "materials": {
            "nd:y3al5o12": {
                "display_name": "Nd:Y3Al5O12",
                "default_absorption": "NDYAG1",
                "default_fluorescence": None,
                "default_excitation": None,
                "scans": ["NDYAG1"],
            },
            "ce:liyf4": {
                "display_name": "Ce:LiYF4",
                "default_absorption": None,
                "default_fluorescence": "CEYLF1",
                "default_excitation": None,
                "scans": ["CEYLF1"],
            },
        },
        "scans": {
            "NDYAG1": {
                "scan_id": "NDYAG1",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "absorption",
                "data_file": "NDYAG1.abs.csv",
                "header": {},
            },
            "CEYLF1": {
                "scan_id": "CEYLF1",
                "material_key": "ce:liyf4",
                "material_name": "Ce:LiYF4",
                "kind": "fluorescence",
                "data_file": "CEYLF1.fluor.csv",
                "header": {},
            },
        },
    }

    material = Material("Nd:Y3Al5O12", catalog=payload)
    with pytest.raises(ValueError):
        material.fluorescence(scan="CEYLF1")
