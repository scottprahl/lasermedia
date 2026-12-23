Usage
=====

The preferred entry point is :class:`lasermedia.material.Material`. It groups
all absorption and fluorescence scans for one material and resolves the default
scan for each kind.

Loading Absorption
------------------

.. code-block:: python

   from lasermedia import Material

   material = Material("Nd:Y3Al5O12")
   absorber = material.absorption()

   wavelengths_nm, mua_per_m = absorber.tabulated()
   mua_532 = absorber.mua(532e-9)
   header = absorber.header()

Loading Fluorescence
--------------------

.. code-block:: python

   from lasermedia import Material

   material = Material("Ce:LiYF4")
   fluorophore = material.fluorescence()

   wavelengths_nm, intensity = fluorophore.tabulated()
   intensity_300 = fluorophore.intensity(300e-9)
   header = fluorophore.header()

Plotting One Material
---------------------

Use the plotting CLI to render all packaged scans for one material:

.. code-block:: bash

   python -m lasermedia.plotting --material "Tm:LiYF4" --outdir plots

This writes deterministic filenames under ``plots/absorption/`` and
``plots/fluorescence/``.

Generating All Static Plots
---------------------------

Render the full plot set in both PNG and SVG formats:

.. code-block:: bash

   make plots

Or call the module directly:

.. code-block:: bash

   python -m lasermedia.plotting --all --outdir plots
