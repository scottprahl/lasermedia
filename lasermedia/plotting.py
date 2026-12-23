"""Static plotting helpers and command-line entry points for ``lasermedia``.

This module turns packaged absorption and fluorescence scans into deterministic
PNG and SVG files. It provides single-scan helpers, material-level batch
rendering, a full-catalog renderer, and the ``python -m lasermedia.plotting``
CLI used by ``make plots``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from .absorption import Absorber
from .catalog import (
    ABSORPTION_KIND,
    FLUORESCENCE_KIND,
    Catalog,
    catalog_payload,
    load_packaged_catalog,
    materials,
)
from .fluorescence import Fluorophore
from .material import Material

plt.switch_backend("Agg")

DEFAULT_OUTPUT_DIR = Path("plots")
DEFAULT_FORMATS = ("png", "svg")
PLOT_SUBDIRS = {
    ABSORPTION_KIND: "absorption",
    FLUORESCENCE_KIND: "fluorescence",
}


def normalize_formats(formats: list[str] | tuple[str, ...] | None = None) -> tuple[str, ...]:
    """Return normalized output formats in the order requested.

    Args:
        formats: Requested format names, optionally including leading dots.
            Duplicate values are removed while preserving order. When omitted or
            empty, the module defaults are used.

    Returns:
        A tuple of normalized file extensions such as ``("png", "svg")``.
    """
    if formats is None:
        return DEFAULT_FORMATS

    normalized: list[str] = []
    for image_format in formats:
        cleaned = image_format.lower().lstrip(".")
        if cleaned and cleaned not in normalized:
            normalized.append(cleaned)

    return tuple(normalized) or DEFAULT_FORMATS


def plot_output_path(
    output_dir: str | Path, kind: str, scan_id: str, image_format: str
) -> Path:
    """Return the deterministic output path for one rendered scan.

    Args:
        output_dir: Root directory where plots will be written.
        kind: Scan kind, currently ``"absorption"`` or ``"fluorescence"``.
        scan_id: Scan id that will be used in the filename.
        image_format: Output extension such as ``"png"`` or ``"svg"``.

    Returns:
        The full output path for the rendered image.

    Raises:
        ValueError: If ``kind`` is not supported by the plotting helpers.
    """
    try:
        subdir = PLOT_SUBDIRS[kind]
    except KeyError as exc:
        raise ValueError(f"unsupported plot kind: {kind}") from exc

    return Path(output_dir) / subdir / f"{scan_id}.{image_format}"


def _render_plot(
    wavelengths: list[float],
    values: list[float],
    output_path: str | Path,
    *,
    title: str,
    ylabel: str,
    color: str,
) -> Path:
    """Render one static line plot to disk.

    Args:
        wavelengths: Tabulated wavelength grid in nanometers.
        values: Tabulated y-values corresponding to ``wavelengths``.
        output_path: File path where the rendered image will be written.
        title: Plot title.
        ylabel: Y-axis label.
        color: Matplotlib color specification for the line.

    Returns:
        The path that was written.
    """
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.plot(wavelengths, values, linewidth=1.4, color=color)
    axis.set_xlabel("Wavelength [nm]")
    axis.set_ylabel(ylabel)
    axis.set_title(title)
    axis.grid(True, alpha=0.25, linewidth=0.5)
    axis.margins(x=0)
    figure.savefig(output, bbox_inches="tight")
    plt.close(figure)
    return output


def plot_absorption(
    name: str,
    output_path: str | Path,
    scan: str | None = None,
    catalog: dict[str, object] | Catalog | None = None,
) -> Path:
    """Render one absorption scan to a static image.

    Args:
        name: Display name of the material to resolve.
        output_path: File path where the image will be written.
        scan: Optional explicit absorption scan id. When omitted, the default
            absorption scan is used.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. When omitted, the packaged catalog on disk is loaded.

    Returns:
        The path that was written.
    """
    absorber = Absorber(name, scan=scan, catalog=catalog)
    wavelengths, values = absorber.tabulated()
    return _render_plot(
        wavelengths,
        values,
        output_path,
        title=f"{absorber.name} ({absorber.scan_id})",
        ylabel="Absorption [1/m]",
        color="#0b5c85",
    )


def plot_fluorescence(
    name: str,
    output_path: str | Path,
    scan: str | None = None,
    catalog: dict[str, object] | Catalog | None = None,
) -> Path:
    """Render one fluorescence scan to a static image.

    Args:
        name: Display name of the material to resolve.
        output_path: File path where the image will be written.
        scan: Optional explicit fluorescence scan id. When omitted, the default
            fluorescence scan is used.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. When omitted, the packaged catalog on disk is loaded.

    Returns:
        The path that was written.
    """
    fluorophore = Fluorophore(name, scan=scan, catalog=catalog)
    wavelengths, values = fluorophore.tabulated()
    return _render_plot(
        wavelengths,
        values,
        output_path,
        title=f"{fluorophore.name} ({fluorophore.scan_id})",
        ylabel="Normalized Fluorescence",
        color="#c35a36",
    )


def plot_scan(
    scan_id: str,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    *,
    formats: list[str] | tuple[str, ...] | None = None,
    catalog: dict[str, object] | Catalog | None = None,
) -> list[Path]:
    """Render one scan by its scan id.

    Args:
        scan_id: Explicit scan id to render.
        output_dir: Root directory where the plot files will be written.
        formats: Optional output formats. When omitted, the default PNG and SVG
            outputs are generated.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. When omitted, the packaged catalog on disk is loaded.

    Returns:
        A list of paths written for the requested formats.

    Raises:
        ValueError: If the scan id is unknown or the scan kind is unsupported.
    """
    payload = catalog_payload(catalog) if catalog is not None else load_packaged_catalog()
    scans = payload.get("scans", {})
    if not isinstance(scans, dict):
        raise ValueError("catalog scans payload is invalid")

    metadata = scans.get(scan_id)
    if not isinstance(metadata, dict):
        raise ValueError(f"unknown scan: {scan_id}")

    name = str(metadata["material_name"])
    kind = str(metadata["kind"])
    outputs: list[Path] = []

    for image_format in normalize_formats(formats):
        output_path = plot_output_path(output_dir, kind, scan_id, image_format)
        if kind == ABSORPTION_KIND:
            outputs.append(
                plot_absorption(name, output_path, scan=scan_id, catalog=payload)
            )
        elif kind == FLUORESCENCE_KIND:
            outputs.append(
                plot_fluorescence(name, output_path, scan=scan_id, catalog=payload)
            )
        else:
            raise ValueError(f"unsupported plot kind: {kind}")

    return outputs


def plot_material(
    name: str,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    *,
    formats: list[str] | tuple[str, ...] | None = None,
    catalog: dict[str, object] | Catalog | None = None,
) -> list[Path]:
    """Render all absorption and fluorescence scans for one material.

    Args:
        name: Display name of the material to render.
        output_dir: Root directory where the plot files will be written.
        formats: Optional output formats. When omitted, the default PNG and SVG
            outputs are generated.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. When omitted, the packaged catalog on disk is loaded.

    Returns:
        A list of all paths written for the material.
    """
    payload = catalog_payload(catalog) if catalog is not None else load_packaged_catalog()
    material = Material(name, catalog=payload)
    outputs: list[Path] = []

    for kind in (ABSORPTION_KIND, FLUORESCENCE_KIND):
        for scan_id in material.scan_ids(kind):
            outputs.extend(plot_scan(scan_id, output_dir, formats=formats, catalog=payload))

    return outputs


def plot_all(
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    *,
    formats: list[str] | tuple[str, ...] | None = None,
    catalog: dict[str, object] | Catalog | None = None,
) -> list[Path]:
    """Render all absorption and fluorescence scans in the packaged catalog.

    Args:
        output_dir: Root directory where the plot files will be written.
        formats: Optional output formats. When omitted, the default PNG and SVG
            outputs are generated.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. When omitted, the packaged catalog on disk is loaded.

    Returns:
        A list of all paths written across the packaged catalog.
    """
    payload = catalog_payload(catalog) if catalog is not None else load_packaged_catalog()
    outputs: list[Path] = []

    for name in materials(payload):
        outputs.extend(plot_material(name, output_dir, formats=formats, catalog=payload))

    return outputs


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser used by ``python -m lasermedia.plotting``.

    Returns:
        A fully configured :class:`argparse.ArgumentParser` for the plotting
        command-line interface.
    """
    parser = argparse.ArgumentParser(description="Render static graphs for lasermedia spectra.")
    targets = parser.add_mutually_exclusive_group()
    targets.add_argument(
        "--all",
        action="store_true",
        help="Render all absorption and fluorescence scans (default).",
    )
    targets.add_argument(
        "--material",
        help="Render all absorption and fluorescence scans for one material.",
    )
    targets.add_argument(
        "--scan",
        help="Render exactly one scan by scan id.",
    )
    parser.add_argument(
        "--format",
        dest="formats",
        action="append",
        choices=("png", "svg"),
        help="Output image format. Repeat for multiple formats. Defaults to png and svg.",
    )
    parser.add_argument(
        "--outdir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory where plots will be written.",
    )
    return parser


def main(
    argv: list[str] | tuple[str, ...] | None = None,
    *,
    catalog: dict[str, object] | Catalog | None = None,
) -> int:
    """Render static graphs from the command line.

    Args:
        argv: Optional command-line arguments. When omitted, arguments are read
            from ``sys.argv``.
        catalog: Optional in-memory catalog payload or :class:`Catalog`
            wrapper. This is primarily useful for tests.

    Returns:
        ``0`` after rendering the requested plots successfully.
    """
    args = build_parser().parse_args(argv)
    payload = catalog_payload(catalog) if catalog is not None else load_packaged_catalog()

    if args.scan:
        outputs = plot_scan(args.scan, args.outdir, formats=args.formats, catalog=payload)
    elif args.material:
        outputs = plot_material(
            args.material,
            args.outdir,
            formats=args.formats,
            catalog=payload,
        )
    else:
        outputs = plot_all(args.outdir, formats=args.formats, catalog=payload)

    print(f"Generated {len(outputs)} plot files in {Path(args.outdir)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
