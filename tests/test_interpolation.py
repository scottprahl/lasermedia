"""Tests for interpolating spectra."""

import math

import numpy as np
import pytest

from lasermedia import Catalog, Material
from lasermedia.interpolation import interpolate_point


def test_interpolate_point():
    """Values are exact in the table, linear between, and nan outside."""
    x, y = [300.0, 400.0, 500.0], [1.0, 3.0, 7.0]
    assert interpolate_point(x, y, 400e-9) == pytest.approx(3)
    assert interpolate_point(x, y, 450e-9) == pytest.approx(5)
    assert interpolate_point([256.0, 512.0, 1024.0], y, 512.0 / 1e9) == 3
    assert math.isnan(interpolate_point(x, y, 299e-9))
    assert math.isnan(interpolate_point(x, y, 501e-9))


def test_ends_of_every_scan():
    """Rounding when converting to meters does not make the first or last value nan."""
    for name in Catalog.from_package().materials():
        material = Material(name)
        for scan in material.absorptions():
            wavelengths, values = scan.tabulated()
            assert scan.mua([wavelengths[0] * 1e-9, wavelengths[-1] * 1e-9]) == pytest.approx([values[0], values[-1]])
        for scan in material.fluorescences():
            wavelengths, values = scan.tabulated()
            ends = scan.intensity((wavelengths[0] * 1e-9, wavelengths[-1] * 1e-9))
            assert ends == pytest.approx([values[0], values[-1]], abs=1e-9)


def test_types():
    """The result has the same type and shape as the wavelengths."""
    absorber = Material("Nd:Y3Al5O12").absorption()
    fluorophore = Material("Ce:LiYF4").fluorescence()
    for function, wavelengths in ((absorber.mua, [532e-9, 808e-9]), (fluorophore.intensity, [300e-9, 310e-9])):
        expected = [function(wavelength) for wavelength in wavelengths]
        assert function(wavelengths) == function(tuple(wavelengths)) == expected
        result = function(np.array([wavelengths, wavelengths]))
        assert isinstance(result, np.ndarray)
        assert result.tolist() == [expected, expected]
    assert np.isnan(absorber.mua(np.array([808e-9, 1064e-9]))).tolist() == [False, True]
    assert absorber.mua(np.array([])).shape == (0,)
