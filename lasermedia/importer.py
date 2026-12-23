"""Import raw legacy spectra into packaged CSV and catalog files.

The legacy NASA laser media data lives in ``src/*.TXT`` files plus the
``src/contents.txt`` index. This module parses those raw files, preserves the
essential header metadata, applies the same normalization rules as the Perl
pipeline, and writes a compact runtime format:

- one CSV file per scan
- one ``catalog.json`` file describing all materials and scans

The public entry points are :func:`parse_legacy_scan`,
:func:`import_legacy_dataset`, and :func:`main`.
"""

from __future__ import annotations

import argparse
import csv
import calendar
import json
from pathlib import Path
import re

from .catalog import (
    ABSORPTION_KIND,
    FLUORESCENCE_KIND,
    SCAN_TYPE_BY_ID,
    empty_catalog,
    load_legacy_index,
    normalize_name,
)

CSV_SUFFIX_BY_KIND = {
    ABSORPTION_KIND: "abs",
    FLUORESCENCE_KIND: "fluor",
    "excitation": "exc",
}

VALUE_LABEL_BY_KIND = {
    ABSORPTION_KIND: "mua_per_m",
    FLUORESCENCE_KIND: "normalized_intensity",
    "excitation": "value",
}

DETECTOR_LABELS = {
    "S1": "phototube",
    "SI": "silicon photodiode",
    "I1": "phototube and silicon photodiode",
    "PS": "lead sulfide",
    "IA": "indium arsenide",
    "IS": "indium antimonide",
    "HT": "mercury cadmium teluride",
    "HS": "mercury cadmium selenide",
}


def _classify_scan(scan_id: str) -> str:
    """Map the legacy record id to a spectrum kind.

    Args:
        scan_id: Legacy numeric scan type token taken from header line 1.

    Returns:
        The normalized scan kind string used by the Python package.

    Raises:
        ValueError: If the legacy scan id is unsupported.
    """
    try:
        return SCAN_TYPE_BY_ID[scan_id]
    except KeyError as exc:
        raise ValueError(f"unsupported legacy scan id: {scan_id}") from exc


def _format_long_date(year: int, month: int, day: int) -> str:
    """Render a date the same way the Perl generator does.

    Args:
        year: Four-digit year.
        month: One-based month number.
        day: Day of month.

    Returns:
        A long-form date string such as ``"22 January 1988"``.
    """
    return f"{day} {calendar.month_name[month]} {year}"


def _parse_compact_legacy_date(value: str) -> str:
    """Convert the first-line compact ``mmddyy`` date into a long-form string.

    Args:
        value: Compact date token from header line 1.

    Returns:
        A long-form date string.

    Raises:
        ValueError: If the compact date token is malformed.
    """
    stripped = value.strip()
    if len(stripped) < 5:
        raise ValueError(f"invalid compact legacy date: {value!r}")

    month = int(stripped[:-4])
    day = int(stripped[-4:-2])
    year = 1900 + int(stripped[-2:])
    return _format_long_date(year, month, day)


def _describe_detector(code: str) -> str:
    """Translate a detector code into the Perl-era label.

    Args:
        code: Detector code from the raw file header.

    Returns:
        A human-readable detector description.
    """
    return DETECTOR_LABELS.get(code, "unknown")


def _describe_incident_polarization(code: str) -> str:
    """Translate the incident polarization code into a compact label.

    Args:
        code: Polarization code from the raw file header.

    Returns:
        A human-readable polarization label.
    """
    if "S" in code:
        return "S-polarization"
    if "P" in code:
        return "P-polarization"
    if "H" in code:
        return "horizontal"
    if "V" in code:
        return "vertical"
    if "U" in code:
        return "unpolarized"
    return "unknown"


def _describe_sample_alignment(code: str) -> str:
    """Translate the sample alignment code into a compact label.

    Args:
        code: Sample alignment token from the raw file header.

    Returns:
        A human-readable alignment label.
    """
    upper = code.upper()
    axis_match = re.search(r"[ABC]", upper)
    if axis_match is not None:
        axis = axis_match.group(0).lower()
        return f"{axis}-crystallographic-axis"

    xyz_match = re.search(r"[XYZ]", upper)
    if xyz_match is not None:
        axis = xyz_match.group(0).lower()
        return f"{axis}-axis"

    return "unknown"


def _parse_program(line: str) -> str:
    """Extract the program name/version from legacy header line 2.

    Args:
        line: Raw second header line.

    Returns:
        A normalized program description string.
    """
    match = re.search(r"PROGRAM +(\S+(?: MAC)?) +(?:VER|VERSION) +(\d+)\.(\d+)", line)
    if match is None:
        return line.strip()
    return f"{match.group(1)} version {match.group(2)}.{match.group(3)}"


def _parse_header_metadata(lines: list[str]) -> dict[str, object]:
    """Parse the legacy header metadata preserved by the Perl implementation.

    Args:
        lines: Full set of raw lines from one legacy scan file.

    Returns:
        A dictionary of parsed header metadata retained in the packaged catalog.

    Raises:
        ValueError: If the expected header structure cannot be parsed.
    """
    first_tokens = lines[0].split()
    if len(first_tokens) < 12:
        raise ValueError(f"cannot parse legacy header line 1: {lines[0]!r}")

    (
        _scan_type,
        header_line_count,
        _column_count,
        original_scan_name,
        sample_code,
        operator_initials,
        excitation_value_um,
        incident_polarization_code,
        detector_code,
        experiment_date_raw,
        _experiment_time_raw,
        _replicate,
    ) = first_tokens[:12]

    third_line = lines[2]
    if "TIME" not in third_line:
        raise ValueError(f"cannot parse legacy header line 3: {third_line!r}")

    record_tokens = third_line.split("TIME", maxsplit=1)[1].split()
    if len(record_tokens) < 8:
        raise ValueError(f"cannot parse legacy record metadata: {third_line!r}")

    recorded_year = int(record_tokens[0])
    recorded_month = int(record_tokens[1])
    recorded_day = int(record_tokens[2])
    recorded_hm = record_tokens[3]
    recorded_seconds = record_tokens[4]
    thickness_mm = float(record_tokens[5])
    temperature_code = record_tokens[6]
    sample_alignment_code = record_tokens[7]

    return {
        "header_line_count": int(header_line_count),
        "original_scan_name": original_scan_name,
        "sample_code": sample_code,
        "operator_initials": operator_initials,
        "program": _parse_program(lines[1]),
        "excitation_wavelength_nm": float(excitation_value_um) * 1000.0,
        "experiment_date_raw": experiment_date_raw,
        "experiment_date": _parse_compact_legacy_date(experiment_date_raw),
        "recorded_date": _format_long_date(recorded_year, recorded_month, recorded_day),
        "recorded_time_hm": recorded_hm.replace(".", ":"),
        "recorded_seconds": recorded_seconds,
        "temperature_code": temperature_code,
        "thickness_mm": thickness_mm,
        "detector_code": detector_code,
        "detector": _describe_detector(detector_code),
        "incident_polarization_code": incident_polarization_code,
        "incident_polarization": _describe_incident_polarization(
            incident_polarization_code
        ),
        "sample_alignment_code": sample_alignment_code,
        "sample_alignment": _describe_sample_alignment(sample_alignment_code),
    }


def _parse_wavelengths(line: str) -> tuple[float, float, float]:
    """Extract wavelength min, max, and spacing in nm from legacy header line 4.

    Args:
        line: Raw fourth header line.

    Returns:
        A three-item tuple containing minimum wavelength, maximum wavelength,
        and wavelength spacing in nanometers.

    Raises:
        ValueError: If the wavelength line is malformed.
    """
    tokens = line.split()
    if len(tokens) < 4:
        raise ValueError(f"cannot parse wavelength line: {line!r}")

    lambda_min_um = float(tokens[-4])
    lambda_max_um = float(tokens[-2])
    delta_um = float(tokens[-1])

    return lambda_min_um * 1000.0, lambda_max_um * 1000.0, delta_um * 1000.0


def _parse_data_block(
    lines: list[str], start_index: int, point_count: int
) -> list[float]:
    """Parse the raw y-values that follow the ``EOH`` marker.

    Args:
        lines: Full set of raw lines from one legacy scan file.
        start_index: Index of the first numeric data value.
        point_count: Number of values expected in the data block.

    Returns:
        Parsed floating-point values in file order.
    """
    values: list[float] = []
    for offset in range(point_count):
        raw_value = lines[start_index + offset].strip()
        values.append(float(raw_value))
    return values


def _process_values(kind: str, values: list[float]) -> list[float]:
    """Apply the same normalization rules used by the Perl tool.

    Args:
        kind: Scan kind being processed.
        values: Raw y-values read from the legacy file.

    Returns:
        Processed values after applying the same Perl-era clamping or
        normalization rules.

    Raises:
        ValueError: If a fluorescence scan has a nonpositive maximum.
    """
    if kind == ABSORPTION_KIND:
        return [float(max(int(value), 1)) for value in values]

    if kind == FLUORESCENCE_KIND:
        ymax = max(values)
        if ymax <= 0:
            raise ValueError("fluorescence scan has a nonpositive maximum")
        return [value / ymax for value in values]

    return values


def parse_legacy_scan(entry) -> tuple[dict[str, object], list[tuple[float, float]]]:
    """Parse one raw legacy scan file into metadata plus tabulated rows.

    Args:
        entry: Legacy entry describing the raw file to parse. The object must
            provide ``stem``, ``material``, and ``source_path`` attributes.

    Returns:
        A two-item tuple containing the packaged scan metadata dictionary and
        the processed tabulated rows as ``(wavelength_nm, value)`` pairs.

    Raises:
        ValueError: If the file structure is invalid or the point count does
            not match the reconstructed wavelength grid.
    """
    lines = entry.source_path.read_text(encoding="latin1").splitlines()
    if len(lines) < 5:
        raise ValueError(f"legacy file is too short: {entry.source_path}")

    first_tokens = lines[0].split()
    scan_id = first_tokens[0]
    kind = _classify_scan(scan_id)
    header = _parse_header_metadata(lines)

    lambda_min_nm, lambda_max_nm, delta_nm = _parse_wavelengths(lines[3])

    eoh_index = next((idx for idx, line in enumerate(lines) if "EOH" in line), None)
    if eoh_index is None:
        raise ValueError(f"missing EOH marker: {entry.source_path}")

    point_count = int(float(lines[eoh_index + 1].strip()))
    raw_values = _parse_data_block(lines, eoh_index + 2, point_count)
    processed_values = _process_values(kind, raw_values)

    expected_points = int(round((lambda_max_nm - lambda_min_nm) / delta_nm + 1))
    if expected_points != point_count:
        raise ValueError(
            "point count mismatch for "
            f"{entry.source_path.name}: expected {expected_points}, "
            f"got {point_count}"
        )

    rows = [
        (lambda_min_nm + idx * delta_nm, processed_values[idx])
        for idx in range(point_count)
    ]

    data_file = f"{entry.stem}.{CSV_SUFFIX_BY_KIND[kind]}.csv"
    metadata = {
        "scan_id": entry.stem,
        "material_name": entry.material,
        "material_key": normalize_name(entry.material),
        "kind": kind,
        "source_file": entry.source_path.name,
        "data_file": data_file,
        "point_count": point_count,
        "wavelength_min_nm": lambda_min_nm,
        "wavelength_max_nm": lambda_max_nm,
        "wavelength_step_nm": delta_nm,
        "header": header,
    }
    return metadata, rows


def _write_csv(
    rows: list[tuple[float, float]], data_file: Path, value_label: str
) -> None:
    """Write one imported spectrum CSV.

    Args:
        rows: Tabulated ``(wavelength_nm, value)`` pairs to write.
        data_file: Output CSV path.
        value_label: Header label for the value column.
    """
    with data_file.open("w", newline="", encoding="utf8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["wavelength_nm", value_label])
        writer.writerows(rows)


def import_legacy_dataset(
    index_path: str | Path, data_dir: str | Path
) -> dict[str, object]:
    """Import the full legacy dataset into ``data_dir``.

    Args:
        index_path: Path to the legacy ``contents.txt`` index file.
        data_dir: Output directory that will receive the imported CSV files and
            generated ``catalog.json`` file.

    Returns:
        The full packaged catalog payload that was written to disk.
    """
    entries = load_legacy_index(index_path)
    output_dir = Path(data_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    catalog = empty_catalog()
    materials = catalog["materials"]
    scans = catalog["scans"]

    for entry in entries:
        metadata, rows = parse_legacy_scan(entry)
        scan_id = metadata["scan_id"]
        kind = metadata["kind"]
        material_key = metadata["material_key"]
        data_file = output_dir / metadata["data_file"]

        _write_csv(rows, data_file, VALUE_LABEL_BY_KIND[kind])
        scans[scan_id] = metadata

        if material_key not in materials:
            materials[material_key] = {
                "display_name": metadata["material_name"],
                "default_absorption": None,
                "default_fluorescence": None,
                "default_excitation": None,
                "scans": [],
            }

        material = materials[material_key]
        material["scans"].append(scan_id)
        default_key = f"default_{kind}"
        if material[default_key] is None:
            material[default_key] = scan_id

    catalog_path = output_dir / "catalog.json"
    with catalog_path.open("w", encoding="utf8") as handle:
        json.dump(catalog, handle, indent=2, sort_keys=True)
        handle.write("\n")

    return catalog


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for importing raw legacy spectra.

    Args:
        argv: Optional command-line arguments. When omitted, arguments are read
            from ``sys.argv``.

    Returns:
        ``0`` after the dataset has been imported successfully.
    """
    project_dir = Path(__file__).resolve().parents[1]
    repo_root = project_dir

    parser = argparse.ArgumentParser(
        description="Import raw legacy spectra into the packaged lasermedia data directory."
    )
    parser.add_argument(
        "--index",
        default=repo_root / "src" / "contents.txt",
        type=Path,
        help="Path to the legacy contents.txt file.",
    )
    parser.add_argument(
        "--outdir",
        default=project_dir / "lasermedia" / "data",
        type=Path,
        help="Directory that will receive imported CSV and catalog files.",
    )
    args = parser.parse_args(argv)

    catalog = import_legacy_dataset(args.index, args.outdir)
    print(
        f"Imported {len(catalog['scans'])} scans across {len(catalog['materials'])} materials "
        f"into {args.outdir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
