# pylint: disable=protected-access
"""Tests for reading the original NASA files, including damaged ones."""

import pytest

from lasermedia import importer
from lasermedia.catalog import LegacyEntry

GOOD = [
    "11100 15  1 01TEST.SP TEST   MS  .5000 U S1 012288 00.01   1",
    "PROGRAM PE-CONVERT     VER 02.30",
    "USER MS  DATE & TIME  1988 01 28 15.06 30.73    1.8000   295K  U",
    "AU1 ND 100     0     0 YAG             0.300000 - 0.302000 .001",
    "EOH",
    "3",
    "10.7",
    "-2.0",
    "30.0",
]


def parse(tmp_path, **changes):
    """Parse a file with some lines replaced, such as line0="..."."""
    lines = [changes.get(f"line{i}", line) for i, line in enumerate(GOOD)]
    path = tmp_path / "TEST.TXT"
    path.write_text("\n".join(lines[: changes.get("count", len(lines))]), encoding="latin1")
    return importer.parse_legacy_scan(LegacyEntry("TEST", "Nd:YAG", path))


def test_good_file(tmp_path):
    """Absorption is truncated to an integer that is at least one."""
    metadata, rows = parse(tmp_path)
    assert metadata["data_file"] == "TEST.abs.csv"
    assert metadata["header"]["program"] == "PE-CONVERT version 02.30"
    assert metadata["header"]["excitation_wavelength_nm"] == 500
    assert [value for _, value in rows] == [10, 1, 30]
    assert [wavelength for wavelength, _ in rows] == pytest.approx([300, 301, 302])


def test_excitation_file(tmp_path):
    """Excitation scans are not changed."""
    metadata, rows = parse(tmp_path, line0=GOOD[0].replace("11100", "11104"))
    assert metadata["kind"] == "excitation"
    assert [value for _, value in rows] == [10.7, -2, 30]


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"count": 3}, "too short"),
        ({"line0": "99999"}, "unsupported legacy scan id"),
        ({"line0": "11100 15"}, "header line 1"),
        ({"line0": GOOD[0].replace("012288", "88")}, "compact legacy date"),
        ({"line2": "USER MS"}, "header line 3"),
        ({"line2": "DATE & TIME 1988 01 28"}, "record metadata"),
        ({"line3": "0.3"}, "wavelength line"),
        ({"line4": "END"}, "missing EOH"),
        ({"line5": "2"}, "point count mismatch"),
        ({"line0": GOOD[0].replace("11100", "11102"), "line6": "0", "line8": "0"}, "nonpositive maximum"),
    ],
)
def test_damaged_file(tmp_path, changes, message):
    """Files that cannot be read raise a ValueError that says why."""
    with pytest.raises(ValueError, match=message):
        parse(tmp_path, **changes)


def test_codes():
    """Codes in the header are described in words."""
    polarization = [importer._describe_incident_polarization(code) for code in "SPHVU?"]
    assert polarization == ["S-polarization", "P-polarization", "horizontal", "vertical", "unpolarized", "unknown"]
    alignment = [importer._describe_sample_alignment(code) for code in "cX?"]
    assert alignment == ["c-crystallographic-axis", "x-axis", "unknown"]
    assert importer._describe_detector("??") == "unknown"
    assert importer._parse_program(" other ") == "other"


def test_main(tmp_path, repo_root, capsys):
    """The command line converts every file, and gives the data in the package."""
    index = repo_root / "data" / "contents.txt"
    assert importer.main(["--index", str(index), "--outdir", str(tmp_path)]) == 0
    assert "Imported 91 scans across 22 materials" in capsys.readouterr().out
    packaged = repo_root / "lasermedia" / "data"
    for path in tmp_path.iterdir():
        assert path.read_text(encoding="utf8") == (packaged / path.name).read_text(encoding="utf8"), path.name
