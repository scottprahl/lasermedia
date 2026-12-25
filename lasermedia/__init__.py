"""Top-level imports for the :mod:`lasermedia` package.

The package is organized around the :class:`lasermedia.material.Material`
class, which groups absorption and fluorescence scans for a named laser
material. Lower-level :class:`lasermedia.absorption.Absorber` and
:class:`lasermedia.fluorescence.Fluorophore` objects expose single-scan access,
while :func:`lasermedia.importer.import_legacy_dataset` converts the raw legacy
``data/*.TXT`` files into the packaged CSV and JSON data used at runtime.

Typical interactive usage is::

    >>> from lasermedia import Material
    >>> material = Material("Nd:Y3Al5O12")
    >>> material.absorption().mua(532e-9)

This module re-exports the most common entry points so that ``help(lasermedia)``
is a useful overview for users exploring the package.
"""

from .absorption import Absorber
from .catalog import Catalog, load_packaged_catalog, materials
from .fluorescence import Fluorophore
from .importer import import_legacy_dataset
from .material import Material

__all__ = (
    "Absorber",
    "Catalog",
    "Fluorophore",
    "Material",
    "import_legacy_dataset",
    "load_packaged_catalog",
    "materials",
)

__version__ = "0.2.0"
__author__ = "Scott Prahl"
__license__ = "MIT"
