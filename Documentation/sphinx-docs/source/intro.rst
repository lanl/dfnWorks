Welcome To dfnWorks
=========================

dfnWorks is a parallelized computational suite to generate three-dimensional 
discrete fracture networks (DFN) and simulate flow and transport. Developed at 
Los Alamos National Laboratory, it has been used to study flow and transport 
in fractured media at scales ranging from millimeters to kilometers. The 
networks are created and meshed using dfnGen, which combines FRAM (the feature 
rejection algorithm for meshing) methodology to stochastically generate 
three-dimensional DFNs with the LaGriT meshing toolbox to create a high-quality 
computational mesh representation. The representation produces a conforming 
Delaunay triangulation suitable for high-performance computing finite volume 
solvers in an intrinsically parallel fashion. Flow through the network is 
simulated with dfnFlow, which utilizes the massively parallel subsurface flow
and reactive transport finite volume code PFLOTRAN, or FEHM. A Lagrangian approach to
simulating transport through the DFN is adopted within dfnTrans to determine
pathlines and solute transport through the DFN. dfnGraph provides graph
(pipe-network) representations of the DFN for fast flow and transport
simulations, including matrix diffusion, and for network analysis such as
pruning. BiGraFV maps the bipartite graph of a DFN onto a PFLOTRAN finite-volume
mesh with one cell per fracture for fast flow and reactive transport. Networks can also be upscaled to continuum meshes (UDFM and ECPM) or
meshed together with the surrounding rock matrix (DFM). Applications of the dfnWorks
suite include nuclear waste repository science, hydraulic fracturing and 
|CO2| sequestration.

.. |CO2| replace:: CO\ :sub:`2`    

To run a workflow using the dfnWorks suite, the pydfnworks package is 
highly recommended. pydfnworks calls various tools in the dfnWorks suite with 
the aim to provide a seamless workflow for scientific applications of dfnWorks.

Obtaining dfnWorks
---------------------------
dfnWorks can be downloaded from https://github.com/lanl/dfnWorks/

A docker container of dfnWorks can be downloaded from https://hub.docker.com/r/ees16/dfnworks 


Citing dfnWorks
---------------
`Hyman, J. D., Karra, S., Makedonska, N., Gable, C. W., Painter, S. L., & 
Viswanathan, H. S. (2015). dfnWorks: A discrete fracture network framework 
for modeling subsurface flow and transport. Computers & Geosciences, 84, 
10-19. <http://www.sciencedirect.com/science/article/pii/S0098300415300261/>`_

*BibTex:*

.. code-block:: none

	@article{hyman2015dfnWorks,
	  title={dfnWorks: A discrete fracture network framework
      for modeling subsurface flow and transport},
	  author={Hyman, Jeffrey D and Karra, Satish and Makedonska,
      Nataliia and Gable, Carl W and Painter, Scott L
      and Viswanathan, Hari S},
	  journal={Computers \& Geosciences},
	  volume={84},
	  pages={10--19},
	  year={2015},
	  publisher={Elsevier}
	}

Versions
-------------------

v2.14.0 - Current
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- Requires LaGriT v3.4. LaGriT v3.4 computes control volumes with cv_dual by default, which writes compressed ``.stor`` files (each distinct coefficient written once) and leaves zero-area connections out of the ``.stor``
- DFNTrans reads compressed ``.stor`` files through the coefficient pointers
- ``correct_stor_file`` (FEHM) reads compressed ``.stor`` files and writes one coefficient per connection, each scaled by its own aperture
- Meshing writes the ``.stor`` with ``nofilter_zero``, so it keeps the zero-area connections the ``.uge`` keeps
- ``fehm_example`` starts from a hydrostatic initial pressure; the TPL example runs PFLOTRAN transient
- Regression suite: per-case ``ignore_metrics`` key; baselines re-recorded with LaGriT v3.4

v2.13.1
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- BiGraFV (``DFN.bigrafv()``): writes the bipartite graph of a DFN as a PFLOTRAN explicit unstructured grid (``.uge``), with one cell per fracture and one face per intersection, plus the six boundary ``.ex`` files and ``dfn_properties.h5``, so PFLOTRAN flow and reactive transport run on the graph without meshing. See :ref:`BiGraFV` and Sutton, Hyman and Navarre-Sitchler (`arXiv:2612.02836 <https://arxiv.org/abs/2612.02836>`_). Contributed by Collin R. Sutton and Alexis Navarre-Sitchler (Colorado School of Mines)
- ``check_graph_uge`` checks a BiGraFV ``.uge`` and its ``.ex`` faces before they are written
- New example ``examples/bigrafv_TPL`` and regression case ``bigrafv_TPL``

v2.12.4
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``mapdfn_ecpm`` option ``cell_area`` (``"flat"``, ``"normal"``, ``"section"``) weights each fracture's porosity and permeability contribution by its area inside the cell instead of assuming a full cut across the cell face
- ECPM anisotropic permeability computed directly as :math:`T(\mathbf{I} - \mathbf{n}\mathbf{n}^{\mathsf{T}})`; fixes the sign of the off-diagonal terms (``lump_diag_terms=True``) and NaN permeability for horizontal fractures
- ECPM cell tagging no longer drops horizontal fractures
- ECPM stair-step ``correction_factor`` now uses each fracture's own normal in every cell (previously the last fracture's normal was applied everywhere); results with ``correction_factor=True`` change
- ``mapdfn_ecpm`` now defaults to ``correction_factor=False``; with the per-fracture fix the stair-step correction raises ECPM flow well above the DFN because the cell tagging already captures the stair-stepped band. Pass ``correction_factor=True`` to restore the previous default
- Unit tests for the ECPM upscaling (``tests/unit/test_mapdfn_ecpm.py``) and expanded Map-DFN documentation

v2.12.3
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- PFLOTRAN results are written as XML VTK (``.vtu``) files with a ParaView time series (``.pvd``) that carries the simulation times, in ``pflotran_vtu_outputs/`` (replaces legacy ``.vtk`` output in ``pflotran_vtk_outputs/``)
- New ``inp2vtu`` and ``parse_pflotran_vtk``; ``inp2vtk_python`` and ``parse_pflotran_vtk_python`` are deprecated aliases
- ``pyvtk`` is no longer a dependency
- UGE mesh check treats round-off-level negative volumes and areas as zero instead of rejecting the mesh, and accepts degenerate Voronoi edges with rFram off
- End-to-end regression suite (``tests/regression``)
- DFNGen computes user-polygon centers and radii from their vertices
- Fixes: rectangular Bingham families, log-normal parameter docs, output-report radius curve, ``make`` rebuild of DFNGen; ``pandas`` declared and Python 3.10 required

v2.12.2
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- dfnGraph reorganized into subpackages (construction, attributes, flow, transport, algorithms, io)
- Doolaeghe et al. size-aware edge conductance models for graph flow (new default), with multiple-paths corrections
- Finite matrix-block TDRW models for graph transport: Dentz slab, annulus, Roubinet, and user-supplied return-time CDF
- ``p32_convention`` option for single- or double-sided (wetted) fracture intensity
- ``disableShorteningIntersections`` option to reject fractures instead of shortening intersections
- Strike/dip and trend/plunge of every fracture normal stored on the DFN object
- NumPy and Python random generators seeded from ``DFN.params['seed']`` for reproducible workflows
- UDFM anisotropic permeability output (PermeabilityX/Y/Z)
- Thread-pool parallel meshing; no global ``fork()`` start method
- Mesh validity policy for invalid UGE cell volumes and connection areas
- Bug fixes in ECPM permeability upscaling, mesh merging, and intersection loading

v2.10
^^^^^^^^^^^^^^^^^^^^^^^^

- Layer-conforming fracture truncation (``layerConformingFractures``)
- Exponential distribution for hydraulic properties; refactored hydraulic properties module
- HDF5 parser for PFLOTRAN output (``parse_pflotran_h5``)
- Two-fracture example with flow and transport
- Bug fixes in LaGriT mesh merging and VTK file matching

v2.9
^^^^^^^^^^^^^^^^^^^^^^^^

- Bingham distribution for fracture orientations
- Fracture intensity P21 (``compute_fracture_p21``)
- Updated orientation plots in the output report: dip/strike support, equal-area rose diagrams, stereonets
- UGE and STOR file conversion rewritten in C++ as a single executable; refactored aperture correction
- Combine particle trajectory AVS files (``combine_avs_trajectories``)
- Balanced MAP DFN (ECPM) upscaling
- Source and target nodes on intersection graphs; pruning fixes
- Modernized packaging (setuptools, ``pyproject.toml``) and log files
- Truncated power-law (TPL) tutorial

v2.8
^^^^^^^^^^^^^^^^^^^^^^^^

- New Meshing Using Poisson Disc Sampling (Requires LaGriT v3.3)
- Conforming Discrete Fracture Matrix Meshing 
- ECPM module using MAP DFN
- Additional bug fixes
- New dfnGraph model capabilities
- TDRW matrix diffusion with finite matrix-block size 

v2.7
^^^^^^^^^^^^^^^^^^^^^^^^

- Python based assignment of domain parameters, fracture families, user defined fractures
- Interactive object interface
- Updated for PFLOTRAN 4.0 compatability 
- Additional bug fixes
- Increased detail of warning and errors


v2.6
^^^^^^^^^^^^^^^^^^^^^^^^

- Hydraulic aperture of fracture based on background stress field
- Bug fixes


v2.5
^^^^^^^^^^^^^^^^^^^^^^^^

- New Generation parameters, family orientation by trend/plunge and dip/strike
- Define fracture families by region
- Updated output report


v2.4
^^^^^^^^^^^^^^^^^^^^^^^^

- New meshing technique (Poisson disc sampling)
- Define fracture families by region
- Updated output report
- Well Package

v2.3
^^^^^^^^^^^^^^^^^^^^^^^^

- Bug fixes in LaGrit Meshing 
- Bug fixes in dfnTrans checking
- Bug fixes in dfnTrans output
- Expanded examples
- Added PDF printing abilities
 

v2.2
^^^^^^^^^^^^^^^^^^^^^^^^

- pydfnWorks updated for python3
- Graph based (pipe-network approximations) for flow and transport
- Bug fixes in LaGrit Meshing 
- Increased functionalities in pydfnworks including the path option
- dfn2graph capabilities
- FEHM flow solver
- Streamline routing option in dfnTrans 
- Time Domain Random Walk in dfnTrans

v2.1
^^^^^^^^^^^^^^^^^^^^^^^^

- Bug fixes in LaGrit Meshing 
- Increased functionalities in pydfnworks including the path option

v2.0
^^^^^^^^^^^^^^^^^^^^^^^^

- New dfnGen C++ code which is much faster than the Mathematica dfnGen. This code has successfully generated networks with 350,000+ fractures. 
- Increased functionality in the pydfnworks package for more streamlined workflow from dfnGen through visualization. 


About this  manual
------------------

This manual covers installing dfnWorks, the inputs to dfnGen, dfnFlow, and
dfnTrans, and the pydfnworks package (:ref:`pydfnworks
<dfnWorks-python-chapter>`), including graph-based analysis and simulations
with dfnGraph. It also contains tutorials and descriptions of the prepared
examples in the ``examples`` directory of the dfnWorks repository, and a
description of some applications of the dfnWorks suite.

Contact
--------

Please email dfnworks@lanl.gov with questions about dfnWorks. Please let us know if you publish using dfnWorks and we'll add it to the :ref:`Publication Page <publications-chapter>`

Contributors
-------------
LANL
^^^^^^^
- Jeffrey D. Hyman
- Matt Sweeney
- Nataliia Makedonska
- Carl Gable
- Hari Viswanathan
- Aric Hagberg
- Shriram Srinivasan 
- Aidan Stansberry 

External
^^^^^^^^^^^^^^
- Satish Karra (PNNL)
- Scott Painter (ORNL)
- Quan Bui (now at LLNL)
- Jeremy Harrod (now at Spectra Logic)
- Thomas Sherman (University of Notre Dame)
- Johannes Krotz  (Oregon State University)
- Yu Chen 
- Rosie Leone (Sandia National Laboratories)
- Collin R. Sutton (Colorado School of Mines)
- Alexis Navarre-Sitchler (Colorado School of Mines)


Copyright Information
----------------------

Documentation:

LA-UR-17-22216

Software copyright:

LA-CC-17-027

Contact Information : dfnworks@lanl.gov

(or copyright) 2018 Triad National Security, LLC. All rights reserved.
 
This program was produced under U.S. Government contract 89233218CNA000001
for Los Alamos National Laboratory (LANL), which is operated by Triad 
National Security, LLC for the U.S. Department of Energy/National Nuclear
Security Administration.
 
All rights in the program are reserved by Triad National Security, LLC, 
and the U.S. Department of Energy/National Nuclear Security Administration.
The Government is granted for itself and others acting on its behalf a 
nonexclusive, paid-up, irrevocable worldwide license in this material 
to reproduce, prepare derivative works, distribute copies to the public,
perform publicly and display publicly, and to permit others to do so.
 

The U.S. Government has rights to use, reproduce, and distribute this software.  
NEITHER THE GOVERNMENT NOR TRIAD NATIONAL SECURITY, LLC MAKES ANY WARRANTY, 
EXPRESS OR IMPLIED, OR ASSUMES ANY LIABILITY FOR THE USE OF THIS SOFTWARE.  
If software is modified to  produce derivative works, such modified 
software should be clearly marked, so as not to confuse it with the 
version available from LANL.

Additionally, this program is free software; you can redistribute it and/or 
modify it under the terms of the GNU General Public License as published by the 
Free Software Foundation; either version 2 of the License, or (at your option) 
any later version. Accordingly, this program is distributed in the hope that it 
will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of 
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public 
License for more details.
 
Additionally, redistribution and use in source and binary forms, with or 
without modification, are permitted provided that the following conditions are 
met:
1.       Redistributions of source code must retain the above copyright notice, 
this list of conditions and the following disclaimer.

2.      Redistributions in binary form must reproduce the above copyright 
notice, this list of conditions and the following disclaimer in the 
documentation and/or other materials provided with the distribution.

3.      Neither the name of Los Alamos National Security, LLC, Los Alamos 
National Laboratory, LANL, the U.S. Government, nor the names of its 
contributors may be used to endorse or promote products derived from this 
software without specific prior written permission.
 
THIS SOFTWARE IS PROVIDED BY LOS ALAMOS NATIONAL SECURITY, LLC AND 
CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT 
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A 
PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL LOS ALAMOS NATIONAL 
SECURITY, LLC OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, 
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, 
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR 
BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER 
IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) 
ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE 
POSSIBILITY OF SUCH DAMAGE.

Additionally, this program is free software; you can redistribute it and/or 
modify it under the terms of the GNU General Public License as published by 
the Free Software Foundation; either version 2 of the License, or (at your 
option) any later version. Accordingly, this program is distributed in the 
hope that it will be useful, but WITHOUT ANY WARRANTY; without even the 
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. 
See the GNU General Public License for more details.
