"""Generate the image in README.rst, using the code shown there."""

import matplotlib.pyplot as plt
from lasermedia import Material

absorber = Material("Nd:Y3Al5O12").absorption()
wavelengths_nm, mua_per_m = absorber.tabulated()
plt.plot(wavelengths_nm, mua_per_m, linewidth=0.8)
plt.xlabel("Wavelength [nm]")
plt.ylabel("Absorption for unity concentration [1/m]")
plt.title("Nd:YAG")
plt.savefig("ndyag.png", dpi=150, bbox_inches="tight")
plt.close()
