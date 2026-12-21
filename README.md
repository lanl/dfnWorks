# README

For information on how to get dfnWorks up and running, please see the document dfnWorks.pdf, in this directory. Documentation is also available [here](https://lanl.github.io/dfnWorks/intro.html)

    https://lanl.github.io/dfnWorks/intro.html

## Native build from github repository

This document contains instructions for setting up dfnWorks natively on your
machine. To setup dfnWorks using Docker instead, see the next section.

### Clone the dnfWorks repository

    $ git clone git@github.com:lanl/dfnWorks.git
    
### Set the LagriT, PETSC, PFLOTRAN, Python, and FEHM paths 

**Before executing dfnWorks,** the following paths must be set:

- dfnWorks_PATH: the dfnWorks repository folder
- PETSC_DIR and PETSC_ARCH: PETSC environmental variables
- PFLOTRAN_EXE:  Path to PFLOTRAN executable 
- LAGRIT_EXE:  Path to LaGriT executable
- FEHM_EXE: Path to FEHM executable

    $ vi dfnWorks/pydfnworks/pydfnworks/general/paths.py

For example:
    
    os.environ['dfnWorks_PATH'] = '/home/<username>/dfnWorks/'    

Alternatively, you can create a ``.dfnworksrc`` file in your home directory with the following format

    {
        "dfnworks_PATH": "<your-home-directory>/src/dfnWorks/",
        "PETSC_DIR": "<your-home-directory>/src/petsc",
        "PETSC_ARCH": "arch-darwin-c-debug",
        "PFLOTRAN_EXE": "<your-home-directory>/src/pflotran/src/pflotran/pflotran",
        "LAGRIT_EXE": "<your-home-directory>/bin/lagrit",
        "FEHM_EXE": "<your-home-directory>//src/xfehm_v3.3.1"
    }

Note that you need to set the dfnworks_path, but the others are optional if you don't want to run those executables

## Installing pydfnworks

Go up into the pydfnworks sub-directory:
    
    $ cd dfnWorks/pydfnworks/

Compile The pydfnWorks Package & Install on Your Local Machine:
   
    $ pip install -r requirements.txt 
    $ pip install . 

If you are on a shared system, please use  

    $ pip install -r requirements.txt --user .
    $ pip install . --user 
    
if you don't have admin privileges.

If this produces an error, then try 

    $ python setup.py install -r requirements.txt
    $ python setup.py install --user

**Note that the python version needs to be consistent with the current release**

## Testing

An end-to-end regression suite runs the shipped examples (generation, meshing,
PFLOTRAN, FEHM, DFNTrans, graph flow) and compares scalar results against
committed baselines:

    $ cd tests/regression
    $ python3 run_regression.py            # baseline tier; --tier all for everything

See `tests/regression/README.md` for tiers, baselines and the HTML report.

Unit tests check individual pydfnworks functions (for example, the ECPM
upscaling in `test_mapdfn_ecpm.py`) against analytic results. They need only
NumPy and run in a few seconds:

    $ python3 -m pytest tests/unit

## Installation Requirements for Native Build
Tools that you will need to run the dfnWorks work flow are described in 
this section. VisIt and ParaView, which enable visualization of desired 
quantities on the DFNs, are optional, but at least one of them is highly 
recommended for visualization. CMake is also optional but allows faster IO 
processing using C++. 

### Operating Systems

dfnWorks currently runs on Macs and Unix machine running Ubuntu. 

### Python 

pydfnworks requires Python 3.10 or newer. We recommend using a conda or
virtual environment.
pydfnworks requires the following python modules: ``numpy``, ``networkx``,
``h5py``, ``scipy``, ``matplotlib``, ``mplstereonet``, ``fpdf``, ``seaborn``,
``mpmath``, and ``pandas``. They are listed in ``pydfnworks/requirements.txt`` and
are installed automatically with pydfnworks, or can be installed directly with

```bash
pip install -r pydfnworks/requirements.txt
```


### LaGriT

The LaGriT meshing toolbox is used to create a high resolution computational 
mesh representation of the DFN in parallel. An algorithm for conforming 
Delaunay triangulation is implemented so that fracture intersections are 
coincident with triangle edges in the mesh and Voronoi control volumes are 
suitable for finite volume flow solvers such as FEHM and PFLOTRAN.

https://github.com/lanl/LaGriT

dfnWorks v2.14+ requires LaGriT v3.4. DFM meshing requires that LaGriT
is built with exodus. 

### PFLOTRAN
PFLOTRAN  is a massively parallel subsurface flow and reactive transport 
code. PFLOTRAN solves a system of partial differential equations for 
multiphase, multicomponent and multi-scale reactive flow and transport in 
porous media. The code is designed to run on leadership-class supercomputers 
as well as workstations and laptops.

http://pflotran.org

### FEHM
FEHM is a subsurface multiphase flow code developed at Los Alamos National 
Laboratory.

https://fehm.lanl.gov

### Paraview

Paraview_ is a parallel, open-source visualisation software. PFLOTRAN can 
output in ``.xmf`` and ``.vtk`` format. These can be imported in Paraview 
for visualization. While not required for running dfnWorks, Paraview is
very helpful for visualizing dfnWorks simulations.

Instructions for downloading and installing Paraview_ can be found at 
http://www.paraview.org/download/ 


