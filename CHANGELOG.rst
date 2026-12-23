Changelog
=========

0.1.0 (unreleased)
------------------
* first version of the Python package, which replaces the web pages made by ``makepages.pl``
* ``Material``, ``Absorber``, and ``Fluorophore`` give the absorption or fluorescence of a laser material at any wavelength
* 69 absorption and 22 fluorescence scans of 22 materials, converted from the NASA files in ``src``
* ``python -m lasermedia.plotting`` draws the spectra as PNG or SVG files
* say that absorption is for unity concentration, so it has to be multiplied by the doping
* wavelengths can be a number, list, tuple, or numpy array
* fix values at the first and last wavelengths of a scan, which could be ``nan`` because of rounding
