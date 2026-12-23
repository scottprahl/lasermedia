"""Tests for finding materials and scans, including errors for damaged catalogs."""

import pytest

from lasermedia import Absorber, Catalog, Material, materials
from lasermedia.catalog import (
    catalog_payload,
    empty_catalog,
    group_entries_by_material,
    load_legacy_index,
    load_packaged_catalog,
    load_series,
    material_headers,
    material_scan_ids,
    resolve_material,
    resolve_scan,
    scan_header,
)


def damaged(**scans):
    """Return a catalog with one material that has two absorption scans."""
    material = {"display_name": "Nd:YAG", "default_absorption": "A", "default_fluorescence": None, "scans": ["A", "B"]}
    return {"materials": {"nd:yag": material}, "scans": scans}


def test_packaged_catalog():
    """The catalog wrapper gives the same results as the functions."""
    catalog = Catalog.from_package()
    assert len(catalog.materials()) == 22
    assert catalog.materials() == materials()
    assert set(catalog.materials("absorption") + catalog.materials("fluorescence")) == set(materials())
    assert "Nd:Y3Al5O12" not in catalog.materials("fluorescence")
    assert catalog.material("nd: y3-al5_O12")["display_name"] == "Nd:Y3Al5O12"
    assert catalog.scan_ids("Nd:Y3Al5O12") == ["NDYAG"]
    assert catalog.scan_ids("Nd:Y3Al5O12", "fluorescence") == []
    assert list(catalog.headers("Nd:Y3Al5O12")) == ["NDYAG"]
    assert catalog_payload(catalog) is catalog.payload


def test_every_scan_loads():
    """Every scan has as many points as the catalog says, in order of wavelength."""
    catalog = load_packaged_catalog()
    for metadata in catalog["scans"].values():
        wavelengths, values = load_series(metadata["data_file"])
        assert len(wavelengths) == len(values) == metadata["point_count"]
        assert wavelengths == sorted(wavelengths)


def test_missing_files(tmp_path):
    """A missing catalog is empty, and a missing scan is an error."""
    assert load_packaged_catalog(tmp_path / "none.json") == empty_catalog()
    with pytest.raises(FileNotFoundError, match="none.csv"):
        load_series("none.csv")


def test_legacy_index(tmp_path):
    """Blank lines are ignored and scans of a material are grouped."""
    index = tmp_path / "contents.txt"
    index.write_text("A\tNd:YAG\n\nB\tNd:YAG\nC\tEr:YAG\n", encoding="latin1")
    groups = group_entries_by_material(load_legacy_index(index))
    assert {name: [entry.stem for entry in group] for name, group in groups.items()} == {
        "Nd:YAG": ["A", "B"],
        "Er:YAG": ["C"],
    }


def test_unknown_names():
    """Names that are not in the catalog are errors."""
    with pytest.raises(ValueError, match="unknown material"):
        Material("unobtainium")
    with pytest.raises(ValueError, match="no fluorescence scan"):
        Material("Nd:Y3Al5O12").fluorescence()
    with pytest.raises(ValueError, match="unknown scan"):
        Material("Nd:Y3Al5O12").absorption(scan="NONE")
    with pytest.raises(ValueError, match="not a fluorescence scan"):
        Material("Nd:Y3Al5O12").fluorescence(scan="NDYAG")
    with pytest.raises(ValueError, match="does not belong"):
        Absorber("Nd:Y3Al5O12", scan="ERYAG")
    with pytest.raises(ValueError, match="per-m"):
        Absorber("Nd:Y3Al5O12", units="per-mm")


@pytest.mark.parametrize(
    "function, message",
    [
        (lambda: catalog_payload(3), "catalog payload"),
        (lambda: resolve_material({"materials": []}, "Nd:YAG"), "materials payload"),
        (lambda: resolve_material({"materials": {"nd:yag": 1}}, "Nd:YAG"), "material payload"),
        (lambda: resolve_scan({"scans": []}, "Nd:YAG", "absorption"), "scans payload"),
        (lambda: resolve_scan(damaged(), "Nd:YAG", "absorption"), "missing scan metadata"),
        (lambda: material_scan_ids({"materials": {"nd:yag": {"scans": 1}}}, "Nd:YAG"), "scan id payload"),
        (lambda: material_scan_ids(damaged() | {"scans": []}, "Nd:YAG", "absorption"), "scans payload"),
        (lambda: material_headers({"scans": []}, "Nd:YAG"), "scans payload"),
        (lambda: material_headers(damaged() | {"scans": []}, "Nd:YAG", "absorption"), "scans payload"),
        (lambda: scan_header({"header": 1}), "header payload"),
    ],
)
def test_damaged_catalog(function, message):
    """Catalogs with the wrong structure raise a ValueError that says what is wrong."""
    with pytest.raises(ValueError, match=message):
        function()


def test_incomplete_catalog():
    """Entries without metadata are left out."""
    catalog = damaged(A={"kind": "absorption", "legacy_header": {"detector": "silicon"}})
    assert material_headers(catalog, "Nd:YAG") == {"A": {"detector": "silicon"}}
    assert material_scan_ids(catalog, "Nd:YAG", "absorption") == ["A"]
    assert materials({"materials": {"a": 1, "b": {"display_name": "B"}}}) == ["B"]
