"""Single-scan absorption access backed by packaged CSV data.

The :class:`Absorber` class resolves one named material and one absorption scan
from the packaged catalog, loads its tabulated data, and provides a minimal API
for interpolation and metadata access. It is the lower-level object returned by
``Material.absorption()`` when a caller wants to work with a specific
absorption scan directly.
"""

from __future__ import annotations

from .catalog import (
    ABSORPTION_KIND,
    Catalog,
    catalog_payload,
    load_packaged_catalog,
    load_series,
    resolve_scan,
    scan_header,
)
from .interpolation import interpolate_point


class Absorber:
    """Represent one imported absorption scan.

    An :class:`Absorber` instance owns one tabulated absorption spectrum,
    exposes the original parsed scan header, and interpolates absorption values
    at requested wavelengths.
    """

    def __init__(
        self,
        name: str,
        scan: str | None = None,
        units: str = "per-m",
        catalog: dict[str, object] | Catalog | None = None,
    ):
        """Load one absorption scan from the packaged catalog.

        Args:
            name: Display name of the material to resolve, such as
                ``"Nd:Y3Al5O12"``.
            scan: Optional explicit scan id. When omitted, the default
                absorption scan for ``name`` is used.
            units: Output units for the tabulated data. Only ``"per-m"`` is
                currently supported.
            catalog: Optional in-memory catalog payload or :class:`Catalog`
                wrapper. When omitted, the packaged catalog on disk is loaded.

        Raises:
            ValueError: If the requested units are unsupported or if the scan
                cannot be resolved from the catalog.
            FileNotFoundError: If the packaged CSV data file is missing.
        """
        if units != "per-m":
            raise ValueError("only 'per-m' is currently supported")

        payload = (
            catalog_payload(catalog) if catalog is not None else load_packaged_catalog()
        )
        metadata = resolve_scan(payload, name, ABSORPTION_KIND, scan=scan)
        self._catalog = payload
        self._metadata = metadata
        self.name = metadata["material_name"]
        self.scan_id = metadata["scan_id"]
        self.units = units
        self.lambda_table, self.mua_table = load_series(metadata["data_file"])

    def mua(self, lambda0):
        """Return interpolated absorption for one wavelength or a sequence.

        Args:
            lambda0: One wavelength in meters or a sequence of wavelengths in
                meters.

        Returns:
            A single absorption value in ``1 / m`` for scalar input, or a list
            of values for sequence input. Values outside the tabulated range are
            returned as ``nan``.
        """
        if isinstance(lambda0, (list, tuple)):
            return [
                interpolate_point(self.lambda_table, self.mua_table, value)
                for value in lambda0
            ]
        return interpolate_point(self.lambda_table, self.mua_table, lambda0)

    def tabulated(self) -> tuple[list[float], list[float]]:
        """Return the tabulated spectrum as wavelength and absorption arrays.

        Returns:
            A two-item tuple containing wavelengths in nanometers and
            absorption values in ``1 / m``.
        """
        return self.lambda_table, self.mua_table

    def header(self) -> dict[str, object]:
        """Return the parsed source header for this scan.

        Returns:
            A shallow copy of the parsed legacy header metadata associated with
            this absorption scan.
        """
        return scan_header(self._metadata)
