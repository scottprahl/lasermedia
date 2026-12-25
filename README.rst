.. |test-badge| image:: https://github.com/scottprahl/lasermedia/actions/workflows/test.yaml/badge.svg
   :target: https://github.com/scottprahl/lasermedia/actions/workflows/test.yaml
   :alt: Testing

.. |coverage-badge| image:: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/scottprahl/lasermedia/badges/coverage.json
   :target: https://github.com/scottprahl/lasermedia/actions/workflows/test.yaml
   :alt: Coverage

.. |pypi-badge| image:: https://img.shields.io/pypi/v/lasermedia?color=4c1
   :target: https://pypi.org/project/lasermedia/
   :alt: PyPI

.. |pyversions-badge| image:: https://img.shields.io/pypi/pyversions/lasermedia?color=4c1
   :target: https://pypi.org/project/lasermedia/
   :alt: Python versions

.. |conda-badge| image:: https://img.shields.io/conda/vn/conda-forge/lasermedia?label=conda&color=4c1
   :target: https://github.com/conda-forge/lasermedia-feedstock
   :alt: Conda

.. |downloads-badge| image:: https://img.shields.io/pypi/dm/lasermedia?color=4c1
   :target: https://pypi.org/project/lasermedia/
   :alt: Downloads

.. |license-badge| image:: https://img.shields.io/github/license/scottprahl/lasermedia?color=4c1
   :target: https://github.com/scottprahl/lasermedia/blob/main/LICENSE.txt
   :alt: License

.. |readthedocs-badge| image:: https://readthedocs.org/projects/lasermedia/badge
   :target: https://lasermedia.readthedocs.io
   :alt: Docs

.. |doi-badge| image:: https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25638192-4c1
   :target: https://doi.org/10.5281/zenodo.25638192
   :alt: DOI

.. |lite-badge| image:: https://img.shields.io/badge/try-JupyterLite-4c1.svg
   :target: https://scottprahl.github.io/lasermedia/
   :alt: Try JupyterLite


lasermedia
==========

=================  =====================================================================
**Testing**        |test-badge| |coverage-badge|
**Package**        |pypi-badge| |conda-badge| |pyversions-badge| |downloads-badge|
**Documentation**  |readthedocs-badge| |doi-badge| |license-badge|
**Explore**        |lite-badge|
=================  =====================================================================

``lasermedia`` is a Python module with absorption and fluorescence spectra of laser
materials such as Nd:YAG, Ho:YAG, and Tm:YLF.  The data are from the NASA Laser Spectra
Database, which was created by Pat Cross at the NASA Langley Research Center and was on
the web until December 2005.

Usage
-----

Plot the absorption spectrum of Nd:YAG:

.. code-block:: python

    import matplotlib.pyplot as plt
    from lasermedia import Material

    absorber = Material("Nd:Y3Al5O12").absorption()
    wavelengths_nm, mua_per_m = absorber.tabulated()
    plt.plot(wavelengths_nm, mua_per_m, linewidth=0.8)
    plt.xlabel("Wavelength [nm]")
    plt.ylabel("Absorption for unity concentration [1/m]")
    plt.title("Nd:YAG")
    plt.show()

.. image:: docs/images/ndyag.png
   :alt: Absorption spectrum of Nd:YAG

The absorption is for unity concentration, as if every site that can be doped were.  Multiply
by the doping to find the absorption of a crystal, for example by 0.01 for 1% Nd:YAG.

Find the absorption at one wavelength, and how the scan was made:

.. code-block:: python

    mua_808 = 0.01 * absorber.mua(808e-9)  # 1/m, for 1% doping and a wavelength in meters
    header = absorber.header()

Some materials have fluorescence scans, which are normalized to a maximum of one:

.. code-block:: python

    fluorophore = Material("Ce:LiYF4").fluorescence()
    wavelengths_nm, intensity = fluorophore.tabulated()
    intensity_310 = fluorophore.intensity(310e-9)

List the materials:

.. code-block:: python

    import lasermedia

    print(lasermedia.materials())
    print(lasermedia.materials(kind="fluorescence"))

Save graphs of every scan of one material, or of all materials:

.. code-block:: bash

    python -m lasermedia.plotting --material "Nd:Y3Al5O12" --outdir plots
    python -m lasermedia.plotting --all --outdir plots

For more examples, see <https://lasermedia.readthedocs.io>

Installation
------------

.. code-block:: bash

    pip install lasermedia

Citation
--------

If you use ``lasermedia`` in academic, instructional, or applied technical work, please cite:

Prahl, S. (2026). *lasermedia: Absorption and fluorescence spectra of laser materials* (Version 0.2.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25638192

BibTeX
~~~~~~

.. code-block:: bibtex

   @software{lasermedia_prahl_2026,
     author    = {Scott Prahl},
     title     = {lasermedia: Absorption and fluorescence spectra of laser materials},
     year      = {2026},
     version   = {0.2.0},
     publisher = {Zenodo},
     doi       = {10.5281/zenodo.25638192},
     url       = {https://doi.org/10.5281/zenodo.25638192}
   }


License
-------

``lasermedia`` is licensed under the terms of the MIT license.
