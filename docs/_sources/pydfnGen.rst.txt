.. _dfnWorks-python-chapter-dfnGen:

pydfnworks: dfnGen
========================================


DFN Class functions used in network generation and meshing

dfnGen
-------

Adding Fracture Families
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.generation.input_checking
    :members: add_fracture_family
    :noindex:

Example:

.. code-block:: python

    DFN.add_fracture_family(shape="ell",
                        distribution="tpl",
                        alpha=1.8,
                        min_radius=1.0,
                        max_radius=5.0,
                        kappa=1.0,
                        theta=0.0,
                        phi=0.0,
                        aspect=2,
                        beta_distribution=1,
                        beta=45.0,
                        p32=1.1,
                        hy_variable='aperture',
                        hy_function='correlated',
                        hy_params={
                            "alpha": 10**-5,
                            "beta": 0.5
                        })


Adding User Fractures
^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: pydfnworks.dfnGen.generation.input_checking.user_defined_fracture_functions
    :members: add_user_fract
    :noindex:

Example:

.. code-block:: python

    DFN.add_user_fract(shape='ell',
                   radii=.4,
                   aspect_ratio=1,
                   translation=[0.2, 0, 0.2],
                   normal_vector=[0, 0, 1],
                   number_of_vertices=8,
                   aperture=1.0e-5)

Adding User Fractures From a File
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                   
.. automodule:: pydfnworks.dfnGen.generation.input_checking.user_defined_fracture_functions
    :members: add_user_fract_from_file
    :noindex:

Example:

.. code-block:: python

    DFN.add_user_fract_from_file(shape="poly",
                   filename = f'{src_path}/polygons.dat',
                   permeability = 1e-12)


Print Parameter Information
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Note: Some of these functions are automatically called when processing the input.

.. automodule:: pydfnworks.dfnGen.generation.input_checking.user_defined_fracture_functions
    :members: print_user_fracture_information

.. automodule:: pydfnworks.dfnGen.generation.input_checking
    :members: print_domain_parameters, print_family_information

Processing Generator Input
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: pydfnworks.dfnGen.generation.input_checking
    :members: check_input
    :noindex:
     
Running the Generator
^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.generation.generator
    :members: dfn_gen, make_working_directory, create_network

Processing Generator Output
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

After the generator runs, ``dfn_gen`` reads its output into the DFN object (fracture centers, radii, normals, polygons, families, and hydraulic properties). These functions are called automatically but can also be used to reload a network.

.. automodule:: pydfnworks.dfnGen.generation.process_generator_output
    :members: parse_params_file, gather_dfn_gen_output, assign_hydraulic_properties, grab_polygon_data

Analysis of Generated DFN 
^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.generation.output_report.gen_output
    :members: output_report

The report includes, for each family, stereonets of the fracture normals and equal-area rose diagrams of strike and dip.

Fracture Orientations
^^^^^^^^^^^^^^^^^^^^^^^^^

The strike, dip, dip direction, trend, and plunge of every fracture normal are computed from ``DFN.normal_vectors`` when the network is loaded and stored as ``DFN.strike``, ``DFN.dip``, ``DFN.dip_direction``, ``DFN.trend``, and ``DFN.plunge`` (in degrees).

.. automodule:: pydfnworks.dfnGen.generation.orientations
    :members: get_fracture_orientations

Fracture Intensity (P21)
^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: pydfnworks.dfnGen.generation.process_generator_output
    :members: compute_fracture_p21
    :noindex:

Example:

.. code-block:: python

    DFN.compute_fracture_p21()
    print(DFN.p21_table)

Additional Information on the Modification of Hydraulic Properties of the DFN 
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Hydraulic properties can be assigned to fractures based on five different models. One can assign hydraulic aperture :math:`b`, permeability, :math:`k`, or transmissivity :math:`T`. Below we present the functions for hydraulic aperture, but the equations for other values are the same.

The first is a perfectly correlated model where the hydraulic property is a function of the fracture radius

.. math:: 
    b = \alpha r^\beta

The keyword for this model is correlated.

The second is a semi-correlated correlated model where the hydraulic property is a function of the fracture radius

.. math::
    \ln(b) = \ln(\alpha r^\beta) + \sqrt{\sigma}\, \mathcal{N}(0,1)

where a stochastic term is included into the correlated model
to account for uncertainty and variability between fractures of the same size. The stochastic term is an independent identically distributed random variable sampled from a normal distribution with mean 0 and variance 1, :math:`\mathcal{N}(0,1)`, and its strength is set by :math:`\sigma`, the variance of :math:`\ln(b)` (the log-variance). Note that the standard deviation of :math:`\ln(b)` is :math:`\sqrt{\sigma}`. This model results in a log-normal distribution of fracture apertures around the power law :math:`\alpha r^\beta`, which is the median, not the mean, for a fracture of radius :math:`r`. We refer to this model as semicorrelated.

The keyword for this model is semi-correlated and the parameter dictionary is ``{"alpha": value, "beta": value, "sigma": value}``.

The third model assumes that there is no correlation between the fracture size and transmissivity and all values are independent identically distributed random variables from a log-normal distribution,

.. math::
    \ln(b) = \ln(\mu) + \sqrt{\sigma}\, \mathcal{N}(0,1)

where :math:`\mu` is the median value (given in physical units, e.g., meters for aperture, not as a logarithm) and :math:`\sigma` is the variance of :math:`\ln(b)`. That is, :math:`\ln(b) \sim \mathcal{N}(\ln\mu, \sigma)`. The arithmetic mean and coefficient of variation (standard deviation divided by mean) of :math:`b` are

.. math::
    \langle b \rangle = \mu\, e^{\sigma/2}, \qquad \mathrm{CV} = \sqrt{e^{\sigma} - 1}.

To obtain a target mean :math:`\langle b \rangle` and coefficient of variation CV, set :math:`\sigma = \ln(1 + \mathrm{CV}^2)` and :math:`\mu = \langle b \rangle / \sqrt{1 + \mathrm{CV}^2}`.

The keyword for this model is log-normal and the parameter dictionary is ``{"mu": value, "sigma": value}``.

The fourth model represents an assumption that in addition to no relationship between size and hydraulic properties, there is no variation between fractures

.. math:: 
    b = \mu

The keyword for this model is constant.

The fifth model draws values that are independent of fracture size from an exponential distribution with rate parameter :math:`\lambda`,

.. math::
    f(b) = \lambda e^{-\lambda b}, \quad b \geq 0

so the mean value is :math:`1/\lambda`. The keyword for this model is exponential and the parameter dictionary is ``{"lam": value}``.

Notes:

See Hyman et al. 2016 “Fracture size and transmissivity correlations: Implications for transport simulations in sparse three-dimensional discrete fracture networks following a truncated power law distribution of fracture size” Water Resources Research for more details

Changes in hydraulic properties are assigned when defining a fracture family or user defined fracture. User defined fractures currently only support constant hydraulic properties.

Hydraulic properties can also be regenerated or overwritten after the network is created. ``generate_hydraulic_values`` draws new values for the whole network or for one family, ``set_fracture_hydraulic_values`` sets values on a list of fractures, and the ``dump_*`` functions write the current values to file.

.. automodule:: pydfnworks.dfnGen.generation.hydraulic.dfn_methods
    :members: generate_hydraulic_values, set_fracture_hydraulic_values

.. automodule:: pydfnworks.dfnGen.generation.hydraulic.io
    :members: dump_hydraulic_values, dump_aperture, dump_perm, dump_transmissivity, dump_fracture_info

Example:

.. code-block:: python

    # draw new log-normal apertures for family 1, then write all values to file
    DFN.generate_hydraulic_values(variable="aperture",
                                  relationship="log-normal",
                                  params={"mu": 1e-4, "sigma": 0.5},
                                  family_id=1)
    DFN.dump_hydraulic_values()


Modification of hydraulic properties of the DFN based on background stress field
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: pydfnworks.dfnGen.generation.stress
    :members: stress_based_apertures 

Meshing - LaGriT
-----------------

Primary DFN meshing driver
^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.meshing.mesh_dfn.mesh_dfn
    :members: mesh_network


Meshing helper methods
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.meshing.mesh_dfn.mesh_dfn_helper
    :members: inp2gmv, inp2vtu, create_mesh_links, run_lagrit_script

.. automodule:: pydfnworks.dfnGen.meshing.add_attribute_to_mesh
    :members: add_variable_to_mesh



UDFM 
--------

Creating an upscaled mesh of the DFN (UDFM)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.meshing.udfm.map2continuum
    :members: map_to_continuum

.. automodule:: pydfnworks.dfnGen.meshing.udfm.upscale
    :members: upscale

``upscale`` writes an anisotropic permeability field. ``mesh_permeability.h5`` contains ``PermeabilityX``, ``PermeabilityY``, and ``PermeabilityZ`` datasets (for PFLOTRAN, use ``PERMEABILITY ANISOTROPIC`` in the material property card), and ``perm_fehm.dat`` contains directional :math:`k_x, k_y, k_z` values for FEHM.

.. automodule:: pydfnworks.dfnGen.meshing.udfm.false_connections
    :members: check_false_connections

Map-DFN upscaling (ECPM)
--------------------------

``mapdfn_ecpm`` maps a DFN onto a uniform grid of cubic cells and writes an equivalent continuous porous medium (ECPM): porosity, isotropic and anisotropic permeability, and tortuosity for every cell, in HDF5 files that PFLOTRAN reads directly. The mapping needs only the fracture normals, centers, radii, apertures, and permeabilities, so it runs without meshing the DFN and scales to large networks.

.. code-block:: python

    DFN.create_network()
    DFN.mapdfn_ecpm(matrix_perm=1e-18,
                    matrix_porosity=0.005,
                    cell_size=20.0,
                    matrix_on=True,
                    cell_area="section")

The cell size must divide each domain dimension evenly. ``mapdfn_ecpm`` runs the following steps:

#. ``setup_domain`` builds the grid, with :math:`n_x n_y n_z` cells of edge length :math:`d` covering the DFN domain.
#. ``mapdfn_tag_cells`` lists the fractures that cross each cell.
#. ``mapdfn_cell_weights`` computes the fraction of each cell covered by each fracture (only when ``cell_area`` is not ``"flat"``).
#. ``mapdfn_upscale`` computes porosity and permeability for each cell.
#. ``write_h5_files`` writes the output files to ``output_dir`` (default ``mapdfn_ecpm/``).

.. list-table:: Output files
   :header-rows: 1
   :widths: 25 75

   * - File
     - Contents
   * - ``mapdfn.h5``
     - All fields on the grid for visualization; open in ParaView as a "PFLOTRAN file". ``Fracture_ID`` is the first fracture in each cell (0 for matrix cells).
   * - ``porosity.h5``
     - Cell porosity (PFLOTRAN ``DATASET``).
   * - ``isotropic_k.h5``
     - Isotropic permeability.
   * - ``anisotropic_k.h5``
     - Diagonal permeability :math:`k_x, k_y, k_z` (use ``PERMEABILITY ANISOTROPIC`` in the PFLOTRAN material card).
   * - ``tortuosity.h5``
     - ``tortuosity_factor`` divided by the cell porosity.
   * - ``materials.h5``
     - Material ID per cell: 1 for active cells. With ``matrix_on=False``, cells that no fracture crosses get ID 0 so PFLOTRAN can make them inactive.

Cell tagging
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

A cell is tagged with fracture :math:`i` when the cell center lies within the fracture radius, measured in the fracture plane, and the fracture plane separates the cell corners (some corners on each side). Only cells inside the fracture's bounding box are tested. Fractures in any orientation are handled, including horizontal ones.

Upscaling
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Each fracture :math:`i` in a tagged cell :math:`c` contributes to the cell porosity and permeability as

.. math::

   \phi_c = \sum_{i \in c} w_{ic} \frac{b_i}{d}, \qquad
   \mathbf{k}_c = \sum_{i \in c} w_{ic} \frac{T_i}{d} \left(\mathbf{I} - \mathbf{n}_i \mathbf{n}_i^{\mathsf{T}}\right),

where :math:`b_i` is the aperture, :math:`T_i = b_i k_i` the transmissivity, :math:`\mathbf{n}_i` the unit normal, :math:`d` the cell size, and :math:`w_{ic} = A_{ic}/d^2` is the area of the fracture inside the cell relative to a cell face (see :ref:`mapdfn-cell-area`). The tensor :math:`T_i(\mathbf{I} - \mathbf{n}_i\mathbf{n}_i^{\mathsf{T}})` conducts in the fracture plane and not along its normal. Porosity is capped at 1. The matrix contributes in parallel with the fractures, so each permeability component is :math:`\max\left(k_m,\ (1 - \phi_c) k_m + k_{f,c}\right)`, where :math:`k_m` is ``matrix_perm`` and :math:`k_{f,c}` the fracture term above. Cells that no fracture crosses get ``matrix_porosity`` and ``matrix_perm``.

PFLOTRAN takes a diagonal permeability, so the off-diagonal terms of :math:`\mathbf{k}_c` are dropped by default. With ``lump_diag_terms=True``, each row of the tensor is summed onto the diagonal instead.

.. _mapdfn-cell-area:

Fracture--cell area weighting
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The ``cell_area`` argument of ``mapdfn_ecpm`` selects the weight :math:`w_{ic}`:

- ``"flat"`` (default): :math:`w_{ic} = 1`. Every fracture is treated as a full cut across the cell face. Inclined fractures cut more cells per unit area than grid-aligned ones, so this overcounts both pore volume and conductance by a factor of up to :math:`\lVert\mathbf{n}_i\rVert_1 \le \sqrt{3}`.
- ``"normal"``: :math:`w_{ic} = 1/\lVert\mathbf{n}_i\rVert_1`, the mean area of a plane section of a cube. Total fracture pore volume is preserved on average, and porosity and conductance are scaled by the same factor for each fracture.
- ``"section"``: :math:`w_{ic}` is the exact area of the fracture plane inside the cell, computed in closed form from the normal and the offset of the cell center from the plane (eight terms per tagged cell). Cells that a fracture only clips at a corner receive small weights, which lowers conductance through stair-stepped fractures more than it lowers pore volume.

Both ``"normal"`` and ``"section"`` treat each fracture as an infinite plane within a tagged cell, need no polygon clipping, and add negligible cost. On the DECOVALEX ECPM unit-test network with 20 m cells, the flat mapping gives 1.49 times the DFN fracture pore volume and a mean residence time (pore volume over outflow) of 530 years against 671 years for the DFN, while ``"section"`` gives 1.04 times the pore volume and 654 years. ``"section"`` is the recommended choice when transport times matter; ``"flat"`` remains the default for backward compatibility.

Stair-step correction factor
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

With ``correction_factor=True``, the anisotropic permeability of each cell is multiplied, per axis, by the stair-step correction of Sweeney et al. (2019),

.. math::

   c(\theta) = 2\sqrt{2} - \frac{2\sqrt{2} - 1}{45^\circ} \left|\theta - 45^\circ\right|,

where :math:`\theta \in [0^\circ, 90^\circ]` is the angle between the axis and the normal of the fracture in the cell closest to :math:`45^\circ`. The factor is 1 for fractures aligned with the grid and :math:`2\sqrt{2}` at :math:`45^\circ`. It is off by default: the tagging already marks every cell the fracture plane passes through, so the flat mapping overestimates conductance and the correction raises it further. It is calibrated for the flat mapping and is not applied with ``cell_area="normal"`` or ``"section"``.

Limitations
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- Dropping the off-diagonal terms leaves a conductance of :math:`T_i \sum_j n_j^2 (1 - n_j^2)` along the fracture normal, up to :math:`2T_i/3` for a fracture at equal angles to all three axes. Flow can leak across inclined fractures that should act only as conduits in their own plane.
- The area weights treat each fracture as an infinite plane inside a tagged cell, so cells at a fracture edge are weighted as if the fracture continued.
- Fractures closer together than the cell size are merged into one cell, so the ECPM cannot resolve their separate connectivity.

Effective permeability
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

After a PFLOTRAN flow run on the ECPM with fixed pressures on two opposite faces, ``mapdfn_effective_perm`` reads the outflow from the ``-mas.dat`` file and inverts Darcy's law for the block-scale permeability.

Functions
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_ecpm
    :members: mapdfn_ecpm

.. automodule:: pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_tag_cells
    :members: mapdfn_tag_cells

.. automodule:: pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_cell_area
    :members: mapdfn_cell_weights, section_area

.. automodule:: pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_upscale
    :members: mapdfn_upscale

.. automodule:: pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_effective_perm
    :members: mapdfn_effective_perm

DFM 
--------

Creating a conforming DFM mesh DFN
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. automodule:: pydfnworks.dfnGen.meshing.dfm.mesh_dfm
    :members:  mesh_dfm



