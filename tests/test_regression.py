"""Regression tests pinned to representative Perl-compatible oracle outputs."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from lasermedia import Absorber, Fluorophore, Material
from lasermedia.catalog import load_legacy_index
from lasermedia.importer import parse_legacy_scan
from lasermedia.plotting import plot_scan


def _read_csv_rows(path: Path) -> list[tuple[float, float]]:
    """Read numeric rows from one imported CSV file."""
    rows: list[tuple[float, float]] = []
    with path.open(newline="", encoding="utf8") as handle:
        reader = csv.reader(handle)
        next(reader, None)
        for wavelength, value in reader:
            rows.append((float(wavelength), float(value)))
    return rows


def _read_perl_rows(path: Path) -> list[tuple[float, float]]:
    """Read numeric rows from one Perl-generated text file."""
    rows: list[tuple[float, float]] = []
    for line in path.read_text(encoding="latin1").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        wavelength, value = stripped.split("\t", maxsplit=1)
        rows.append((float(wavelength), float(value)))
    return rows


def _assert_rows_match(
    actual: list[tuple[float, float]], expected: list[tuple[float, float]]
) -> None:
    """Assert that two tabulated spectra match within a tight tolerance."""
    assert len(actual) == len(expected)
    for (actual_x, actual_y), (expected_x, expected_y) in zip(actual, expected):
        assert actual_x == pytest.approx(expected_x, abs=1e-9)
        assert actual_y == pytest.approx(expected_y, rel=1e-12, abs=1e-12)


def test_header_parsing_from_representative_raw_files(repo_root: Path) -> None:
    """Representative raw scans should parse into the expected header metadata."""
    entries = {
        entry.stem: entry for entry in load_legacy_index(repo_root / "src" / "contents.txt")
    }

    ndyag_metadata, _ = parse_legacy_scan(entries["NDYAG"])
    ceylf1_metadata, _ = parse_legacy_scan(entries["CEYLF1"])

    assert ndyag_metadata["header"]["experiment_date"] == "22 January 1988"
    assert ndyag_metadata["header"]["recorded_date"] == "28 January 1988"
    assert ndyag_metadata["header"]["detector"] == "phototube"
    assert ceylf1_metadata["header"]["experiment_date"] == "15 August 1994"
    assert ceylf1_metadata["header"]["recorded_date"] == "6 April 1995"
    assert ceylf1_metadata["header"]["incident_polarization"] == "unpolarized"


def test_absorption_import_matches_perl_oracle_and_clamps(
    imported_dataset: dict[str, object],
    oracle_data_dir: Path,
    perl_name_id_by_stem: dict[str, str],
) -> None:
    """Absorption imports should clamp nonpositive values and match the oracle."""
    data_dir = Path(imported_dataset["data_dir"])
    actual = _read_csv_rows(data_dir / "CRLSAF1.abs.csv")
    name_id = perl_name_id_by_stem["CRLSAF1"]
    expected = _read_perl_rows(oracle_data_dir / f"{name_id}-abs.txt")

    _assert_rows_match(actual, expected)
    assert min(value for _, value in actual) == 1.0


def test_fluorescence_import_matches_perl_oracle_and_normalizes(
    imported_dataset: dict[str, object],
    oracle_data_dir: Path,
    perl_name_id_by_stem: dict[str, str],
) -> None:
    """Fluorescence imports should normalize to unity and match the oracle."""
    data_dir = Path(imported_dataset["data_dir"])
    actual = _read_csv_rows(data_dir / "CEYLF1.fluor.csv")
    name_id = perl_name_id_by_stem["CEYLF1"]
    expected = _read_perl_rows(oracle_data_dir / f"{name_id}-ems.txt")

    _assert_rows_match(actual, expected)
    assert max(value for _, value in actual) == pytest.approx(1.0)


def test_duplicate_scan_resolution_uses_catalog_default() -> None:
    """Materials with many scans should resolve their default scan deterministically."""
    material = Material("Tm:LiYF4")

    scan_ids = material.scan_ids("absorption")

    assert len(scan_ids) > 1
    assert material.metadata()["default_absorption"] == scan_ids[0]
    assert material.absorption().scan_id == scan_ids[0]


def test_interpolation_matches_known_oracle_wavelengths(
    oracle_data_dir: Path,
    perl_name_id_by_stem: dict[str, str],
) -> None:
    """Interpolated values should match exact-table and midpoint oracle values."""
    absorption_rows = _read_perl_rows(
        oracle_data_dir / f"{perl_name_id_by_stem['CRLSAF1']}-abs.txt"
    )
    fluor_rows = _read_perl_rows(
        oracle_data_dir / f"{perl_name_id_by_stem['CEYLF1']}-ems.txt"
    )

    absorber = Absorber("Cr:LiSrAlF6")
    fluorophore = Fluorophore("Ce:LiYF4")

    abs_left = absorption_rows[20]
    abs_right = absorption_rows[21]
    abs_mid_nm = (abs_left[0] + abs_right[0]) / 2.0
    abs_mid_value = (abs_left[1] + abs_right[1]) / 2.0

    fluor_left = fluor_rows[10]
    fluor_right = fluor_rows[11]
    fluor_mid_nm = (fluor_left[0] + fluor_right[0]) / 2.0
    fluor_mid_value = (fluor_left[1] + fluor_right[1]) / 2.0

    assert absorber.mua(abs_left[0] * 1e-9) == pytest.approx(abs_left[1])
    assert absorber.mua(abs_mid_nm * 1e-9) == pytest.approx(abs_mid_value)
    assert fluorophore.intensity(fluor_left[0] * 1e-9) == pytest.approx(fluor_left[1])
    assert fluorophore.intensity(fluor_mid_nm * 1e-9) == pytest.approx(fluor_mid_value)


def test_plot_generation_smoke_creates_png_and_svg(tmp_path: Path) -> None:
    """Plot generation should create both PNG and SVG outputs for one real scan."""
    outputs = plot_scan("NDYAG", tmp_path)

    assert [path.relative_to(tmp_path).as_posix() for path in outputs] == [
        "absorption/NDYAG.png",
        "absorption/NDYAG.svg",
    ]
    assert all(path.exists() and path.stat().st_size > 0 for path in outputs)
