"""Material-level accessors that group packaged scans by display name.

This module exposes the :class:`Material` convenience class, which is the
recommended entry point for most users. A :class:`Material` resolves a display
name, keeps track of all related absorption and fluorescence scans, and returns
lower-level :class:`~lasermedia.absorption.Absorber` and
:class:`~lasermedia.fluorescence.Fluorophore` objects as needed.
"""

from __future__ import annotations

from .absorption import Absorber
from .catalog import (
    ABSORPTION_KIND,
    Catalog,
    FLUORESCENCE_KIND,
    catalog_payload,
    material_headers,
    material_metadata,
    material_scan_ids,
    normalize_name,
)
from .fluorescence import Fluorophore


class Material:
    """Represent one material with zero or more absorption and fluorescence scans.

    The class wraps the grouped catalog metadata for a display name and offers
    simple methods to inspect available scans, access parsed headers, and
    resolve default absorption or fluorescence spectra.
    """

    def __init__(self, name: str, catalog: dict[str, object] | Catalog | None = None):
        """Resolve one material and keep access to its grouped scan metadata.

        Args:
            name: Display name of the material to resolve.
            catalog: Optional in-memory catalog payload or :class:`Catalog`
                wrapper. When omitted, the packaged catalog on disk is loaded.

        Raises:
            ValueError: If ``name`` is not present in the catalog.
        """
        self._catalog = catalog_payload(catalog)
        self._metadata = material_metadata(self._catalog, name)
        self.name = str(self._metadata["display_name"])
        self.key = normalize_name(self.name)

    def metadata(self) -> dict[str, object]:
        """Return grouped metadata for this material.

        Returns:
            A shallow copy of the grouped material metadata, including default
            scan ids and per-kind scan lists.
        """
        return dict(self._metadata)

    def scan_ids(self, kind: str | None = None) -> list[str]:
        """Return scan ids for this material, optionally filtered by kind.

        Args:
            kind: Optional scan kind such as ``"absorption"`` or
                ``"fluorescence"``. When omitted, all scan ids are returned.

        Returns:
            Scan ids in the order they appear in the packaged catalog.
        """
        return material_scan_ids(self._catalog, self.name, kind=kind)

    def headers(self, kind: str | None = None) -> dict[str, dict[str, object]]:
        """Return parsed source headers for all matching scans.

        Args:
            kind: Optional scan kind used to filter the returned headers.

        Returns:
            A mapping from scan id to a copied parsed header dictionary.
        """
        return material_headers(self._catalog, self.name, kind=kind)

    def header(self, kind: str, scan: str | None = None) -> dict[str, object]:
        """Return the parsed source header for one scan of this material.

        Args:
            kind: Scan kind to resolve.
            scan: Optional explicit scan id. When omitted, the default scan for
                ``kind`` is used.

        Returns:
            A shallow copy of the parsed header metadata for the resolved scan.
        """
        return Catalog(self._catalog).header(self.name, kind, scan=scan)

    def absorption(self, scan: str | None = None, units: str = "per-m") -> Absorber:
        """Return one absorption scan for this material.

        Args:
            scan: Optional explicit absorption scan id. When omitted, the
                default absorption scan is used.
            units: Output units requested for the returned absorber.

        Returns:
            An :class:`Absorber` bound to the resolved scan.
        """
        return Absorber(self.name, scan=scan, units=units, catalog=self._catalog)

    def absorptions(self, units: str = "per-m") -> list[Absorber]:
        """Return all absorption scans for this material.

        Args:
            units: Output units requested for each returned absorber.

        Returns:
            A list of :class:`Absorber` objects in catalog order.
        """
        return [
            Absorber(self.name, scan=scan_id, units=units, catalog=self._catalog)
            for scan_id in self.scan_ids(ABSORPTION_KIND)
        ]

    def fluorescence(self, scan: str | None = None) -> Fluorophore:
        """Return one fluorescence scan for this material.

        Args:
            scan: Optional explicit fluorescence scan id. When omitted, the
                default fluorescence scan is used.

        Returns:
            A :class:`Fluorophore` bound to the resolved scan.
        """
        return Fluorophore(self.name, scan=scan, catalog=self._catalog)

    def fluorescences(self) -> list[Fluorophore]:
        """Return all fluorescence scans for this material.

        Returns:
            A list of :class:`Fluorophore` objects in catalog order.
        """
        return [
            Fluorophore(self.name, scan=scan_id, catalog=self._catalog)
            for scan_id in self.scan_ids(FLUORESCENCE_KIND)
        ]
