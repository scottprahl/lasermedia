lasermedia
==========

by Scott Prahl

``lasermedia`` is the Python rewrite of the legacy laser material spectra
tooling. It packages imported absorption and fluorescence scans from the NASA
laser media data files and exposes them through a ``Material``-first API.

Usage
-----

Load one material and access its absorption data:

.. code-block:: python

    from lasermedia import Material

    material = Material("Nd:Y3Al5O12")
    absorber = material.absorption()

    wavelengths_nm, mua_per_m = absorber.tabulated()
    mua_532 = absorber.mua(532e-9)
    header = absorber.header()

Load fluorescence data for a material that has emission scans:

.. code-block:: python

    from lasermedia import Material

    material = Material("Ce:LiYF4")
    fluorophore = material.fluorescence()

    wavelengths_nm, intensity = fluorophore.tabulated()
    intensity_300 = fluorophore.intensity(300e-9)
    header = fluorophore.header()

Render static graphs for one material:

.. code-block:: bash

    python -m lasermedia.plotting --material "Nd:Y3Al5O12" --outdir plots

Generate the full static graph set (PNG and SVG):

.. code-block:: bash

    make plots

For more examples and the full API, see
``https://lasermedia.readthedocs.io`` when published or build the local docs
with ``make html``.

Installation
------------

Create the uv-managed development environment:

.. code-block:: bash

    make venv

Import the legacy raw data into the packaged data directory:

.. code-block:: bash

    make import-data

License
-------

``lasermedia`` is licensed under the terms of the MIT license.
