"""Pytest coverage for static plot generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from lasermedia.plotting import main, normalize_formats, plot_material, plot_scan


@pytest.fixture(name="sample_catalog")
def sample_catalog_payload() -> dict[str, object]:
    """Return a compact catalog payload for plotting tests."""
    return {
        "materials": {
            "er:yag": {
                "display_name": "Er:YAG",
                "default_absorption": "ERYAG",
                "default_fluorescence": None,
                "default_excitation": None,
                "scans": ["ERYAG"],
            },
            "nd:y3al5o12": {
                "display_name": "Nd:Y3Al5O12",
                "default_absorption": "NDYAG",
                "default_fluorescence": "NDYLF",
                "default_excitation": None,
                "scans": ["NDYAG", "NDYLF"],
            },
        },
        "scans": {
            "ERYAG": {
                "scan_id": "ERYAG",
                "material_key": "er:yag",
                "material_name": "Er:YAG",
                "kind": "absorption",
                "data_file": "ERYAG.abs.csv",
                "header": {},
            },
            "NDYAG": {
                "scan_id": "NDYAG",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "absorption",
                "data_file": "NDYAG.abs.csv",
                "header": {},
            },
            "NDYLF": {
                "scan_id": "NDYLF",
                "material_key": "nd:y3al5o12",
                "material_name": "Nd:Y3Al5O12",
                "kind": "fluorescence",
                "data_file": "NDYLF.fluor.csv",
                "header": {},
            },
        },
    }


@pytest.fixture(name="patched_plot_series")
def patched_plot_series_loaders(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the scan data loaders used by the plotting helpers."""
    monkeypatch.setattr(
        "lasermedia.absorption.load_series",
        lambda _data_file: ([300.0, 400.0], [1.0, 2.0]),
    )
    monkeypatch.setattr(
        "lasermedia.fluorescence.load_series",
        lambda _data_file: ([900.0, 950.0], [0.25, 1.0]),
    )


def test_plot_material_writes_grouped_scan_files(
    tmp_path: Path,
    sample_catalog: dict[str, object],
    patched_plot_series,
) -> None:
    """Plotting one material should create absorption and fluorescence outputs."""
    _ = patched_plot_series
    outputs = plot_material(
        "Nd:Y3Al5O12",
        tmp_path,
        formats=["png", "svg"],
        catalog=sample_catalog,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in outputs] == [
        "absorption/NDYAG.png",
        "absorption/NDYAG.svg",
        "fluorescence/NDYLF.png",
        "fluorescence/NDYLF.svg",
    ]
    assert all(path.exists() for path in outputs)


def test_plotting_main_generates_all_cataloged_scan_files(
    tmp_path: Path,
    sample_catalog: dict[str, object],
    patched_plot_series,
) -> None:
    """The CLI entry point should render all scans when called with no scope flags."""
    _ = patched_plot_series
    status = main(["--all", "--outdir", str(tmp_path)], catalog=sample_catalog)

    assert status == 0
    assert (tmp_path / "absorption" / "ERYAG.png").exists()
    assert (tmp_path / "absorption" / "ERYAG.svg").exists()
    assert (tmp_path / "absorption" / "NDYAG.png").exists()
    assert (tmp_path / "absorption" / "NDYAG.svg").exists()
    assert (tmp_path / "fluorescence" / "NDYLF.png").exists()
    assert (tmp_path / "fluorescence" / "NDYLF.svg").exists()


def test_plotting_main_with_one_material_or_scan(tmp_path: Path, capsys) -> None:
    """The command line can draw one material or one scan of the packaged data."""
    assert main(["--material", "Nd:Y3Al5O12", "--format", "png", "--outdir", str(tmp_path / "a")]) == 0
    assert main(["--scan", "CEYLF1", "--format", "svg", "--outdir", str(tmp_path / "b")]) == 0
    files = [path.relative_to(tmp_path).as_posix() for path in sorted(tmp_path.rglob("*.*g"))]
    assert files == ["a/absorption/NDYAG.png", "b/fluorescence/CEYLF1.svg"]
    assert "Generated 1 plot files" in capsys.readouterr().out


def test_formats() -> None:
    """Formats lose their dots and duplicates, and default to PNG and SVG."""
    assert normalize_formats() == ("png", "svg")
    assert normalize_formats([]) == ("png", "svg")
    assert normalize_formats([".PNG", "png", "pdf"]) == ("png", "pdf")


def test_plotting_errors(tmp_path: Path) -> None:
    """Scans that cannot be drawn are errors."""
    with pytest.raises(ValueError, match="unknown scan"):
        plot_scan("NONE", tmp_path)
    with pytest.raises(ValueError, match="scans payload"):
        plot_scan("NONE", tmp_path, catalog={"scans": []})
    excitation = {"scans": {"A": {"material_name": "Nd:YAG", "kind": "excitation"}}}
    with pytest.raises(ValueError, match="unsupported plot kind"):
        plot_scan("A", tmp_path, catalog=excitation)
