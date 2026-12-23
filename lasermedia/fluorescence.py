"""Single-scan fluorescence access backed by packaged CSV data.

The :class:`Fluorophore` class resolves one named material and one fluorescence
scan from the packaged catalog, loads the normalized emission data, and
provides interpolation plus header access. It is the lower-level object
returned by ``Material.fluorescence()`` when a caller wants one specific
emission scan.
"""

from __future__ import annotations

from .catalog import (
    Catalog,
    FLUORESCENCE_KIND,
    catalog_payload,
    load_packaged_catalog,
    load_series,
    resolve_scan,
    scan_header,
)
from .interpolation import interpolate_point


class Fluorophore:
    """Represent one imported fluorescence scan.

    A :class:`Fluorophore` instance owns one normalized fluorescence spectrum
    and provides access to both the tabulated values and the parsed source
    header metadata.
    """

    def __init__(
        self,
        name: str,
        scan: str | None = None,
        catalog: dict[str, object] | Catalog | None = None,
    ):
        """Load one fluorescence scan from the packaged catalog.

        Args:
            name: Display name of the material to resolve.
            scan: Optional explicit fluorescence scan id. When omitted, the
                default fluorescence scan for ``name`` is used.
            catalog: Optional in-memory catalog payload or :class:`Catalog`
                wrapper. When omitted, the packaged catalog on disk is loaded.

        Raises:
            ValueError: If the scan cannot be resolved from the catalog.
            FileNotFoundError: If the packaged CSV data file is missing.
        """
        payload = (
            catalog_payload(catalog) if catalog is not None else load_packaged_catalog()
        )
        metadata = resolve_scan(payload, name, FLUORESCENCE_KIND, scan=scan)
        self._catalog = payload
        self._metadata = metadata
        self.name = metadata["material_name"]
        self.scan_id = metadata["scan_id"]
        self.lambda_table, self.intensity_table = load_series(metadata["data_file"])

    def intensity(self, lambda0):
        """Return interpolated normalized fluorescence at one or more wavelengths.

        Args:
            lambda0: One wavelength in meters or a sequence of wavelengths in
                meters.

        Returns:
            A single normalized fluorescence value for scalar input, or a list
            of values for sequence input. Values outside the tabulated range are
            returned as ``nan``.
        """
        if isinstance(lambda0, (list, tuple)):
            return [
                interpolate_point(self.lambda_table, self.intensity_table, value)
                for value in lambda0
            ]
        return interpolate_point(self.lambda_table, self.intensity_table, lambda0)

    def tabulated(self) -> tuple[list[float], list[float]]:
        """Return the tabulated spectrum as wavelength and intensity arrays.

        Returns:
            A two-item tuple containing wavelengths in nanometers and
            normalized fluorescence values.
        """
        return self.lambda_table, self.intensity_table

    def header(self) -> dict[str, object]:
        """Return the parsed source header for this scan.

        Returns:
            A shallow copy of the parsed legacy header metadata associated with
            this fluorescence scan.
        """
        return scan_header(self._metadata)
