"""Catalog helpers for packaged laser material spectra.

This module owns the small JSON-backed catalog format used by ``lasermedia`` at
runtime. It provides:

- lookup helpers for material names and scan ids
- convenience wrappers around the packaged ``catalog.json`` payload
- CSV readers for packaged tabulated spectra
- lightweight utilities for the legacy ``src/contents.txt`` index

Most users interact with these helpers indirectly through
:class:`lasermedia.material.Material`, but the functions here are also useful
for scripts, tests, and interactive inspection.
"""

from __future__ import annotations

from dataclasses import dataclass
import csv
import json
from pathlib import Path

ABSORPTION_KIND = "absorption"
FLUORESCENCE_KIND = "fluorescence"
EXCITATION_KIND = "excitation"

SCAN_TYPE_BY_ID = {
    "11100": ABSORPTION_KIND,
    "11102": FLUORESCENCE_KIND,
    "11104": EXCITATION_KIND,
}


@dataclass(frozen=True)
class LegacyEntry:
    """Reference to one raw legacy spectrum file.

    The legacy ``src/contents.txt`` file maps a scan stem to a display name.
    Each :class:`LegacyEntry` stores that mapping along with the fully resolved
    path to the raw ``.TXT`` scan file.
    """

    stem: str
    material: str
    source_path: Path


@dataclass(frozen=True)
class Catalog:
    """Lightweight wrapper around the packaged catalog payload.

    The wrapper does not add new data structures. It simply provides method
    names that are convenient in interactive use and forwards to the module
    functions defined below.
    """

    payload: dict[str, object]

    @classmethod
    def from_package(cls) -> "Catalog":
        """Load the packaged catalog from ``lasermedia/data``.

        Returns:
            A :class:`Catalog` instance backed by the packaged catalog on disk.
        """
        return cls(load_packaged_catalog())

    def materials(self, kind: str | None = None) -> list[str]:
        """Return available material names.

        Args:
            kind: Optional scan kind used to filter the returned materials.

        Returns:
            Sorted display names for materials present in the catalog.
        """
        return materials(self.payload, kind=kind)

    def material(self, name: str) -> dict[str, object]:
        """Return grouped metadata for one material.

        Args:
            name: Display name of the material to resolve.

        Returns:
            Grouped metadata for the resolved material.
        """
        return material_metadata(self.payload, name)

    def resolve(
        self, name: str, kind: str, scan: str | None = None
    ) -> dict[str, object]:
        """Resolve a material name and kind to one scan metadata record.

        Args:
            name: Display name of the material to resolve.
            kind: Scan kind to resolve.
            scan: Optional explicit scan id. When omitted, the default scan for
                ``kind`` is used.

        Returns:
            The scan metadata dictionary for the resolved scan.
        """
        return resolve_scan(self.payload, name, kind, scan=scan)

    def scan_ids(self, name: str, kind: str | None = None) -> list[str]:
        """Return scan ids for one material, optionally filtered by kind.

        Args:
            name: Display name of the material.
            kind: Optional scan kind used to filter the results.

        Returns:
            Scan ids in catalog order.
        """
        return material_scan_ids(self.payload, name, kind=kind)

    def header(
        self, name: str, kind: str, scan: str | None = None
    ) -> dict[str, object]:
        """Return the parsed source header for one resolved scan.

        Args:
            name: Display name of the material to resolve.
            kind: Scan kind to resolve.
            scan: Optional explicit scan id. When omitted, the default scan for
                ``kind`` is used.

        Returns:
            A shallow copy of the parsed header for the resolved scan.
        """
        metadata = self.resolve(name, kind, scan=scan)
        return scan_header(metadata)

    def headers(
        self, name: str, kind: str | None = None
    ) -> dict[str, dict[str, object]]:
        """Return parsed source headers for one material.

        Args:
            name: Display name of the material to inspect.
            kind: Optional scan kind used to filter the returned headers.

        Returns:
            A mapping from scan id to copied parsed header metadata.
        """
        return material_headers(self.payload, name, kind=kind)


def normalize_name(name: str) -> str:
    """Normalize a user-facing material name for lookups.

    Args:
        name: User-facing material name.

    Returns:
        A lowercased, punctuation-stripped key suitable for dictionary lookups.
    """
    normalized = name.lower()
    normalized = normalized.replace(" ", "")
    normalized = normalized.replace("-", "")
    normalized = normalized.replace("_", "")
    return normalized


def catalog_payload(
    catalog: dict[str, object] | Catalog | None = None,
) -> dict[str, object]:
    """Normalize the accepted catalog input forms into one payload dict.

    Args:
        catalog: Either a raw catalog payload, a :class:`Catalog` wrapper, or
            ``None`` to request the packaged on-disk catalog.

    Returns:
        A raw catalog payload dictionary.

    Raises:
        ValueError: If ``catalog`` is not a supported input type.
    """
    if isinstance(catalog, Catalog):
        return catalog.payload
    if catalog is None:
        return load_packaged_catalog()
    if not isinstance(catalog, dict):
        raise ValueError("catalog payload is invalid")
    return catalog


def empty_catalog() -> dict[str, object]:
    """Return the empty catalog payload shape.

    Returns:
        A dictionary with empty ``materials`` and ``scans`` mappings.
    """
    return {
        "materials": {},
        "scans": {},
    }


def packaged_data_dir() -> Path:
    """Return the on-disk directory used for packaged data files.

    Returns:
        The package-local ``lasermedia/data`` directory.
    """
    return Path(__file__).resolve().parent / "data"


def packaged_catalog_path() -> Path:
    """Return the packaged catalog file path.

    Returns:
        The full path to the packaged ``catalog.json`` file.
    """
    return packaged_data_dir() / "catalog.json"


def load_legacy_index(index_path: str | Path) -> list[LegacyEntry]:
    """Load the ``src/contents.txt`` file.

    Args:
        index_path: Path to the legacy ``contents.txt`` index file.

    Returns:
        A list of :class:`LegacyEntry` objects in file order.
    """
    path = Path(index_path)
    entries: list[LegacyEntry] = []

    for raw_line in path.read_text(encoding="latin1").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        stem, material = line.split("\t", maxsplit=1)
        entries.append(
            LegacyEntry(
                stem=stem,
                material=material,
                source_path=path.parent / f"{stem}.TXT",
            )
        )

    return entries


def group_entries_by_material(
    entries: list[LegacyEntry],
) -> dict[str, list[LegacyEntry]]:
    """Group raw entries by their display material name.

    Args:
        entries: Legacy entries to group.

    Returns:
        A mapping from display material name to matching legacy entries.
    """
    grouped: dict[str, list[LegacyEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.material, []).append(entry)
    return grouped


def load_packaged_catalog(path: str | Path | None = None) -> dict[str, object]:
    """Load the packaged catalog JSON.

    Args:
        path: Optional explicit path to a catalog file. When omitted, the
            packaged ``catalog.json`` file is used.

    Returns:
        The decoded catalog payload. If the file does not exist, an empty
        catalog payload is returned.
    """
    catalog_path = Path(path) if path is not None else packaged_catalog_path()
    if not catalog_path.exists():
        return empty_catalog()

    with catalog_path.open(encoding="utf8") as handle:
        return json.load(handle)


def materials(
    catalog: dict[str, object] | None = None, kind: str | None = None
) -> list[str]:
    """Return available material names from a catalog payload.

    Args:
        catalog: Optional raw catalog payload. When omitted, the packaged
            catalog on disk is used.
        kind: Optional scan kind used to filter the returned materials.

    Returns:
        Sorted display names for materials that match the requested filter.
    """
    payload = catalog_payload(catalog)
    catalog_materials = payload.get("materials", {})
    names: list[str] = []

    for metadata in catalog_materials.values():
        if not isinstance(metadata, dict):
            continue
        if kind is None or metadata.get(f"default_{kind}") is not None:
            names.append(str(metadata["display_name"]))

    return sorted(names)


def resolve_material(
    catalog: dict[str, object] | Catalog | None, name: str
) -> dict[str, object]:
    """Resolve one material name to its grouped catalog metadata.

    Args:
        catalog: Catalog payload or wrapper used for lookups.
        name: Display name of the material to resolve.

    Returns:
        The grouped material metadata dictionary.

    Raises:
        ValueError: If the catalog payload is invalid or the material is
            unknown.
    """
    payload = catalog_payload(catalog)
    catalog_materials = payload.get("materials", {})
    if not isinstance(catalog_materials, dict):
        raise ValueError("catalog materials payload is invalid")

    material = catalog_materials.get(normalize_name(name))
    if material is None:
        raise ValueError(f"unknown material: {name}")
    if not isinstance(material, dict):
        raise ValueError("material payload is invalid")
    return material


def resolve_scan(
    catalog: dict[str, object] | Catalog | None,
    name: str,
    kind: str,
    scan: str | None = None,
) -> dict[str, object]:
    """Resolve a material and kind to one scan metadata record.

    Args:
        catalog: Catalog payload or wrapper used for lookups.
        name: Display name of the material to resolve.
        kind: Scan kind to resolve.
        scan: Optional explicit scan id. When omitted, the default scan for
            ``kind`` is used.

    Returns:
        The metadata dictionary for the resolved scan.

    Raises:
        ValueError: If the catalog payload is invalid, the scan is unknown, or
            the scan does not match the requested material/kind.
    """
    payload = catalog_payload(catalog)
    scans = payload.get("scans", {})
    if not isinstance(scans, dict):
        raise ValueError("catalog scans payload is invalid")

    if scan is not None:
        metadata = scans.get(scan)
        if metadata is None:
            raise ValueError(f"unknown scan: {scan}")
        if metadata.get("kind") != kind:
            raise ValueError(f"scan {scan} is not a {kind} scan")
        if metadata.get("material_key") not in (None, normalize_name(name)):
            raise ValueError(f"scan {scan} does not belong to {name}")
        return metadata

    material = resolve_material(payload, name)
    scan_id = material.get(f"default_{kind}")
    if scan_id is None:
        raise ValueError(f"no {kind} scan available for {name}")

    metadata = scans.get(scan_id)
    if metadata is None:
        raise ValueError(f"catalog is missing scan metadata for {scan_id}")
    return metadata


def material_scan_ids(
    catalog: dict[str, object] | Catalog | None,
    name: str,
    kind: str | None = None,
) -> list[str]:
    """Return scan ids for one material in catalog order.

    Args:
        catalog: Catalog payload or wrapper used for lookups.
        name: Display name of the material to inspect.
        kind: Optional scan kind used to filter the returned ids.

    Returns:
        Scan ids in catalog order.
    """
    payload = catalog_payload(catalog)
    material = resolve_material(payload, name)

    scan_ids = material.get("scans", [])
    if not isinstance(scan_ids, list):
        raise ValueError("material scan id payload is invalid")

    if kind is None:
        return list(scan_ids)

    scans = payload.get("scans", {})
    if not isinstance(scans, dict):
        raise ValueError("catalog scans payload is invalid")

    return [
        scan_id
        for scan_id in scan_ids
        if isinstance(scans.get(scan_id), dict) and scans[scan_id].get("kind") == kind
    ]


def material_headers(
    catalog: dict[str, object] | Catalog | None,
    name: str,
    kind: str | None = None,
) -> dict[str, dict[str, object]]:
    """Return parsed source headers for all matching scans of one material.

    Args:
        catalog: Catalog payload or wrapper used for lookups.
        name: Display name of the material to inspect.
        kind: Optional scan kind used to filter the returned headers.

    Returns:
        A mapping from scan id to copied parsed header metadata.
    """
    payload = catalog_payload(catalog)
    scans = payload.get("scans", {})
    if not isinstance(scans, dict):
        raise ValueError("catalog scans payload is invalid")

    headers: dict[str, dict[str, object]] = {}
    for scan_id in material_scan_ids(payload, name, kind=kind):
        metadata = scans.get(scan_id)
        if isinstance(metadata, dict):
            headers[scan_id] = scan_header(metadata)
    return headers


def material_metadata(
    catalog: dict[str, object] | Catalog | None, name: str
) -> dict[str, object]:
    """Return grouped metadata for one material.

    Args:
        catalog: Catalog payload or wrapper used for lookups.
        name: Display name of the material to inspect.

    Returns:
        A grouped metadata dictionary containing default scan ids and per-kind
        scan lists.
    """
    payload = catalog_payload(catalog)
    material = resolve_material(payload, name)
    display_name = str(material["display_name"])

    return {
        "display_name": display_name,
        "material_key": normalize_name(display_name),
        "default_absorption": material.get("default_absorption"),
        "default_fluorescence": material.get("default_fluorescence"),
        "default_excitation": material.get("default_excitation"),
        "scan_ids": material_scan_ids(payload, display_name),
        "absorption_scans": material_scan_ids(payload, display_name, ABSORPTION_KIND),
        "fluorescence_scans": material_scan_ids(
            payload, display_name, FLUORESCENCE_KIND
        ),
        "excitation_scans": material_scan_ids(payload, display_name, EXCITATION_KIND),
    }


def load_series(data_file: str) -> tuple[list[float], list[float]]:
    """Load one tabulated CSV file from the packaged data directory.

    Args:
        data_file: Filename of the packaged CSV file relative to the package
            data directory.

    Returns:
        A two-item tuple containing wavelengths in nanometers and tabulated
        values.

    Raises:
        FileNotFoundError: If the packaged CSV file does not exist.
    """
    data_path = packaged_data_dir() / data_file
    if not data_path.exists():
        raise FileNotFoundError(
            f"missing packaged data file: {data_file}. Run scripts/import_legacy_data.py first."
        )

    wavelengths: list[float] = []
    values: list[float] = []

    with data_path.open(newline="", encoding="utf8") as handle:
        reader = csv.reader(handle)
        next(reader, None)
        for row in reader:
            wavelengths.append(float(row[0]))
            values.append(float(row[1]))

    return wavelengths, values


def scan_header(metadata: dict[str, object]) -> dict[str, object]:
    """Return a copy of the parsed source header from one scan metadata record.

    Args:
        metadata: Scan metadata dictionary from the packaged catalog.

    Returns:
        A shallow copy of the parsed header dictionary.

    Raises:
        ValueError: If the stored header payload is not a dictionary.
    """
    header = metadata.get("header")
    if header is None:
        header = metadata.get("legacy_header", {})

    if not isinstance(header, dict):
        raise ValueError("scan header payload is invalid")

    return dict(header)
