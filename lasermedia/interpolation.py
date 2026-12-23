"""Shared interpolation helpers for tabulated spectra.

The public spectrum objects in :mod:`lasermedia` store wavelength grids in
nanometers but accept interpolation requests in meters so they resemble the
``biospectra`` API. This module holds the common scalar interpolation logic
used by both absorption and fluorescence scans.
"""

from __future__ import annotations

from bisect import bisect_left
import math

import numpy as np

ROUNDING_NM = 1e-6


def interpolate_point(wavelengths_nm: list[float], values: list[float], wavelength_m: float) -> float:
    """Linearly interpolate one scalar wavelength.

    Args:
        wavelengths_nm: Monotonic wavelength grid in nanometers.
        values: Tabulated values that correspond to ``wavelengths_nm``.
        wavelength_m: Requested wavelength in meters.

    Returns:
        The linearly interpolated value at ``wavelength_m``. If the wavelength
        falls outside the tabulated range, ``math.nan`` is returned.
    """
    wavelength_nm = wavelength_m * 1e9
    # converting from meters may put an endpoint slightly outside the table
    if wavelength_nm < wavelengths_nm[0] - ROUNDING_NM or wavelength_nm > wavelengths_nm[-1] + ROUNDING_NM:
        return math.nan

    right = bisect_left(wavelengths_nm, wavelength_nm)
    if right == 0:
        return values[0]
    if right == len(wavelengths_nm):
        return values[-1]
    if wavelengths_nm[right] == wavelength_nm:
        return values[right]

    left = right - 1
    x0 = wavelengths_nm[left]
    x1 = wavelengths_nm[right]
    y0 = values[left]
    y1 = values[right]
    return y0 + (wavelength_nm - x0) * (y1 - y0) / (x1 - x0)


def interpolate(wavelengths_nm: list[float], values: list[float], lambda0):
    """Linearly interpolate one wavelength or several.

    Args:
        wavelengths_nm: Monotonic wavelength grid in nanometers.
        values: Tabulated values that correspond to ``wavelengths_nm``.
        lambda0: One wavelength in meters, or a list, tuple, or numpy array of them.

    Returns:
        A single value for one wavelength, a list for a list or tuple, or a numpy
        array of the same shape for a numpy array. Values outside the tabulated
        range are ``nan``.
    """
    if isinstance(lambda0, np.ndarray):
        flat = [interpolate_point(wavelengths_nm, values, value) for value in lambda0.flat]
        return np.array(flat, dtype=float).reshape(lambda0.shape)
    if isinstance(lambda0, (list, tuple)):
        return [interpolate_point(wavelengths_nm, values, value) for value in lambda0]
    return interpolate_point(wavelengths_nm, values, lambda0)
