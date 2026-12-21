__author__ = "Jeffrey Hyman"
__version__ = "2.9.6"
__maintainer__ = "Jeffrey Hyman"
__email__ = "jhyman@lanl.gov"
"""
DFN object. 
"""

import os
import sys
import ntpath
from datetime import datetime
from time import time
import numpy as np


class DFNWORKS():
    '''
    Class for DFN Generation and meshing
    Parameters
    ----------
        jobname: name of job, also the folder where output files are stored
        
        ncpu: number of CPUs used in the job
        
        dfnGen file: the name of the dfnGen input file
        
        dfnFlow file: the name of the dfnFlow input file
        
        dfnTrans file: the name of the dfnFlow input file
        
        local prefix: indicates that the name contains only the most local directory
        
        vtu_file: the name of the XML VTK (.vtu) mesh file written by inp2vtu
        
        vtk_file: deprecated name of vtu_file
        
        inp_file: the name of the INP file
        
        uge_file: the name of the UGE file
        
        mesh_type: the type of mesh
        
        perm_file: the name of the file containing permeabilities 
        
        aper_file: the name of the file containing apertures 
        
        perm_cell file: the name of the file containing cell permeabilities 
        
        aper_cell_file: the name of the file containing cell apertures

        h : FRAM length scale

    Returns
    -------
        None

    Notes
    -----
        None
    '''

    from pydfnworks.general.paths import define_paths, print_paths, valid, compile_dfn_exe, check_dfngen_version
    from pydfnworks.general.legal import legal

    from pydfnworks.general.images import failure, success
    from pydfnworks.general.general_functions import dump_time, print_run_time, print_parameters, go_home, to_pickle, from_pickle,  call_executable, check_input_paths, set_seed
    from pydfnworks.general.logging import initialize_log_file, print_log


    # dfnGen functions
    import pydfnworks.dfnGen

    from pydfnworks.dfnGen.generation.input_checking.check_input import check_input, print_domain_parameters
    from pydfnworks.dfnGen.generation.generator import dfn_gen, make_working_directory, create_network
    from pydfnworks.dfnGen.generation.process_generator_output import parse_params_file, gather_dfn_gen_output, assign_hydraulic_properties, grab_polygon_data, compute_fracture_p21
    from pydfnworks.dfnGen.generation.output_report.gen_output import output_report

    from pydfnworks.dfnGen.generation.hydraulic.dfn_methods import generate_hydraulic_values, set_fracture_hydraulic_values
    from pydfnworks.dfnGen.generation.hydraulic.io import dump_hydraulic_values, dump_aperture, dump_perm, dump_transmissivity, dump_fracture_info

    from pydfnworks.dfnGen.generation.stress import stress_based_apertures
    from pydfnworks.dfnGen.generation.orientations import get_fracture_orientations
    from pydfnworks.dfnGen.generation.input_checking.parameter_dictionaries import load_parameters
    from pydfnworks.dfnGen.generation.input_checking.fracture_family import add_fracture_family, print_family_information
    from pydfnworks.dfnGen.generation.input_checking.add_fracture_family_to_params import write_fracture_families, reorder_fracture_families
    from pydfnworks.dfnGen.generation.input_checking.user_defined_fracture_functions import add_user_fract, add_user_fract_from_file, write_user_fractures_to_file, print_user_fracture_information

    ## Functions from mesh_dfn dir
    from pydfnworks.dfnGen.meshing.mesh_dfn.mesh_dfn import mesh_network
    from pydfnworks.dfnGen.meshing.mesh_dfn.mesh_dfn_helper import inp2gmv, create_mesh_links, inp2vtk_python, inp2vtu, gather_mesh_information, run_lagrit
    from pydfnworks.dfnGen.meshing.mesh_dfn.poisson_driver import create_lagrit_parameters_file
    from pydfnworks.dfnGen.meshing.mesh_dfn.lagrit_merge_mesh import create_merge_poly_scripts, create_final_merge_script
    from pydfnworks.dfnGen.meshing.mesh_dfn.run_meshing import mesh_fractures_header,merge_network, check_for_missing_edges
    
    from pydfnworks.dfnGen.pruning.cleanup_after_prune import clean_up_files_after_prune, edit_params, write_poly_info, edit_radii_final, edit_normal_vectors, edit_translations, write_surface_area, edit_polygons, clean_up_after_prune
    from pydfnworks.dfnGen.pruning.prepare_for_pruning import edit_intersection_files

    from pydfnworks.dfnGen.meshing.add_attribute_to_mesh import add_variable_to_mesh

    # udfm meshing functions 
    from pydfnworks.dfnGen.meshing.udfm.map2continuum import map_to_continuum
    from pydfnworks.dfnGen.meshing.udfm.map2continuum_helper import in_domain, gather_points
    from pydfnworks.dfnGen.meshing.udfm.upscale import upscale
    from pydfnworks.dfnGen.meshing.udfm.false_connections import check_false_connections

    # meshing well package 
    from pydfnworks.dfnGen.well_package.wells import tag_well_in_mesh, find_well_intersection_points, combine_well_boundary_zones, cleanup_wells, run_find_well_intersection_points, convert_well_to_polyline_avs, well_point_of_intersection, expand_well

    # mapdfn ECPM functions
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_ecpm import mapdfn_ecpm 
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_tag_cells import mapdfn_tag_cells
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_upscale import mapdfn_upscale
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_effective_perm import mapdfn_effective_perm
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_ecpm import mapdfn_ecpm 
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_tag_cells import mapdfn_tag_cells
    from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_upscale import mapdfn_upscale

    from pydfnworks.dfnGen.meshing.dfm.mesh_dfm import mesh_dfm

    from pydfnworks.dfnGen.meshing.edfn.mesh_edfn import mesh_edfn, write_edfn_lagrit_script, process_edfn_output

    # dfnFlow
    import pydfnworks.dfnFlow
    from pydfnworks.dfnFlow.flow import dfn_flow, create_dfn_flow_links, set_flow_solver
    from pydfnworks.dfnFlow.pflotran import lagrit2pflotran, pflotran, parse_pflotran_vtk, parse_pflotran_vtk_python, parse_pflotran_h5, pflotran_cleanup, write_perms_and_correct_volumes_areas, zone2ex, dump_h5_files
    from pydfnworks.dfnFlow.uge_tools import correct_uge_file, check_graph_uge
    from pydfnworks.dfnFlow.fehm import correct_stor_file, fehm
    from pydfnworks.dfnFlow.mass_balance import effective_perm

    # dfnTrans
    import pydfnworks.dfnTrans
    from pydfnworks.dfnTrans.transport import dfn_trans, copy_dfn_trans_files, run_dfn_trans, create_dfn_trans_links, check_dfn_trans_run_files
    from pydfnworks.dfnTrans.combine_avs_trajectories import combine_avs_trajectories 

    # dfnGraph
    import pydfnworks.dfnGraph
    from pydfnworks.dfnGraph.construction.create_graph import create_graph
    from pydfnworks.dfnGraph.construction.source_target import add_fracture_source, add_fracture_target
    from pydfnworks.dfnGraph.io.serialization import dump_json_graph, load_json_graph, plot_graph, dump_fractures
    from pydfnworks.dfnGraph.algorithms.pruning import k_shortest_paths_backbone, greedy_edge_disjoint, current_flow_threshold
    from pydfnworks.dfnGraph.flow.graph_flow import run_graph_flow
    from pydfnworks.dfnGraph.flow.metrics import compute_dQ
    from pydfnworks.dfnGraph.transport.graph_transport import run_graph_transport

    ## BiGraFV
    from pydfnworks.dfnGraph.bigrafv.graph_uge import make_connection_data_frame, make_cell_data_frame, convert_graph_to_data_frames, add_boundary_nodes_as_cells, add_boundary_nodes_as_conns
    from pydfnworks.dfnGraph.bigrafv.compute_graph_to_pflotran_geometries import compute_graph_to_pflotran_geometries
    from pydfnworks.dfnGraph.bigrafv.write_graph_uge import write_graph_uge
    from pydfnworks.dfnGraph.bigrafv.bigrafv import bigrafv
    from pydfnworks.dfnGraph.bigrafv.extract_graph_boundaries_from_dfn import extract_graph_boundaries_from_dfn, parse_boundary_ex
    from pydfnworks.dfnGraph.bigrafv.dump_h5_file_for_graph_perm import dump_h5_file_for_graph_perm
    from pydfnworks.dfnGraph.bigrafv.write_boundary_ex import write_boundary_ex,write_boundary_ex_files, write_ex
    def __init__(self,
                 jobname=None,
                 ncpu=4,
                 dfnGen_file=None,
                 dfnFlow_file=None,
                 dfnTrans_file=None,
                 path=None,
                 prune_file=None,
                 flow_solver="PFLOTRAN",
                 inp_file="full_mesh.inp",
                 uge_file="full_mesh.uge",
                 mat_file='materialid.dat',
                 stor_file=None,
                 vtk_file=None,
                 vtu_file=None,
                 num_nodes=None,
                 cell_based_aperture=False,
                 store_polygon_data=True,
                 pickle_file=None,
                 log_filename=None,
                 log_time=True):
        
        ## initialize variables 
        self.num_frac = int
        self.h = float
        self.visual_mode = bool
        self.dudded_points = int
        self.domain = {'x': 0, 'y': 0, 'z': 0}
        # Set from params['rFram'] by parse_params_file() during dfn_gen. Stays
        # None on a flow-only restart from an existing mesh, where no params
        # file was read; correct_uge_file() treats None as "unknown" rather than
        # assuming rFram was off.
        self.r_fram = None

        self.aper_cell_file = 'aper_node.dat'
        self.perm_cell_file = 'perm_node.dat'
        self.aper_file = 'aperture.dat'
        self.perm_file = 'perm.dat'

        self.fracture_families = []
        self.user_ell_params = []
        self.user_rect_params = []
        self.user_poly_params = []

        self.polygons = dict

        self.material_ids = float

        self.num_nodes = num_nodes
        # vtk_file is the deprecated name of vtu_file (legacy .vtk output was
        # replaced by XML .vtu); a .vtk name is converted to .vtu.
        if vtu_file is None and vtk_file is not None:
            vtu_file = os.path.splitext(vtk_file)[0] + '.vtu'
        self.vtu_file = vtu_file
        self.vtk_file = vtk_file
        self.inp_file = inp_file
        self.uge_file = uge_file
        self.mat_file = mat_file
        self.stor_file = stor_file
        self.flow_solver = flow_solver

        self.cell_based_aperture = cell_based_aperture
        self.path = path
        self.prune_file = prune_file
        self.logging = True
        self.store_polygon_data = store_polygon_data
        self.pickle_filename = pickle_file

        ## Job name
        if jobname:
            self.jobname = jobname
            self.local_jobname = ntpath.basename(self.jobname)
        else:
            self.jobname = os.getcwd() + os.sep + "dfnWorks_output"
            self.local_jobname = "dfnWorks_output"
        # Log file 
        if not log_filename:
            self.log_filename = os.getcwd() + os.sep + self.local_jobname + ".log" 
        else:
            self.log_filename = os.getcwd() + os.sep + log_filename

        self.initialize_log_file(time = log_time)
        now = datetime.now()
        self.start_time = now
        statement = f"Starting at {now}"
        self.print_log(statement) 

        ## check is define_paths has been run yet
        if not 'dfnworks_PATH' in os.environ:
            self.legal()
            self.print_log("--> Creating DFN Object: Starting" )
            self.define_paths()

        if dfnGen_file:
            self.dfnGen_file = dfnGen_file
            self.local_dfnGen_file = ntpath.basename(self.dfnGen_file)
            self.output_file = ntpath.basename(self.dfnGen_file)
        else:
            self.dfnGen_file = self.local_jobname + "_dfnGen_input.dat"
            self.local_dfnGen_file = self.local_jobname + "_dfnGen_input.dat"
            self.output_file = self.local_jobname + "_dfnGen_output_file.dat"

        if dfnFlow_file:
            self.dfnFlow_file = dfnFlow_file
            self.local_dfnFlow_file = ntpath.basename(self.dfnFlow_file)
        else:
            self.dfnFlow_file = None
            self.local_dfnFlow_file = None

        if dfnTrans_file:
            self.dfnTrans_file = dfnTrans_file
            self.local_dfnTrans_file = ntpath.basename(self.dfnTrans_file)
        else:
            self.dfnTrans_file = None
            self.local_dfnTrans_file = None

        if pickle_file:
            self.print_log(f"--> Loading DFN from pickled object file {pickle_file}" )
            self.from_pickle()
            # overwrite jobname information from pickle file
            self.jobname = jobname 
            self.local_jobname = ntpath.basename(self.jobname) 
            self.path = path
            self.prune_file = prune_file

        self.ncpu = ncpu
        self.params, self.mandatory_params = self.load_parameters()
        # self.print_log("\n--> Creating DFN Object: Starting")
        self.start_time = time()
        self.print_parameters()
      # check paths
        self.check_input_paths() 

        self.print_log("--> Creating DFN Object: Complete" )


    def __del__(self):
        try:
            print(f"--> {self.local_jobname} completed/exited " )
            pass
        except Exception:
            print("--> Job completed/exited")
            pass

#         elapsed = time() - self.start_time
#         time_sec = elapsed
#         time_min = elapsed / 60
#         time_hrs = elapsed / 3600
#         self.print_log(f"\n--> Total Run Time: {time_sec:.2e} seconds / {time_min:.2e} minutes / {time_hrs:.2e} hours")
#         output = '''
# \t\t\t*********************************************
# \t\t\t*   Thank you for using dfnWorks            *
# \t\t\t*   Learn more at https://dfnworks.lanl.gov *
# \t\t\t*   Contact us at dfnworks@lanl.gov         *
# \t\t\t*********************************************
# '''
#         self.print_log(output)

# def commandline_options():
#     """Read command lines for use in dfnWorks.

#     Parameters
#     ----------
#         None

#     Returns
#     ---------
#         options : argparse function
#             command line options

#     Notes
#     ---------
#         Options:
#             -name : string
#                 Path to working directory (Mandatory)
#             -ncpu : int
#                 Number of CPUS (Optional, default=4)
#             -input : string
#                 Input file with paths to run files (Mandatory if the next three options are not specified)
#             -prune_file : string
#                 Absolute path to the prune Input File
#             -path : string
#                 Path to another DFN run that you want to base the current run from
#             -cell : bool
#                 True/False Set True for use with cell based aperture and permeabuility (Optional, default=False)
#     """

#     import argparse

#     parser = argparse.ArgumentParser(
#         description="Command Line Arguments for dfnWorks")
#     parser.add_argument("-name",
#                         "--jobname",
#                         default="",
#                         type=str,
#                         help="jobname")
#     parser.add_argument("-ncpu",
#                         "--ncpu",
#                         default=4,
#                         type=int,
#                         help="Number of CPUs")
#     parser.add_argument("-input",
#                         "--input_file",
#                         default="",
#                         type=str,
#                         help="input file with paths to run files")
#     parser.add_argument("-path",
#                         "--path",
#                         default="",
#                         type=str,
#                         help="Path to directory for sub-network runs")
#     parser.add_argument("-cell",
#                         "--cell",
#                         default=False,
#                         action="store_true",
#                         help="Binary For Cell Based Apereture / Perm")
#     parser.add_argument("-prune_file",
#                         "--prune_file",
#                         default="",
#                         type=str,
#                         help="Path to prune DFN list file")
#     options = parser.parse_args()
#     if options.jobname == "":
#         error = "Error: Jobname is required. Exiting.\n"
#         sys.stderr.write(error)
#         sys.exit(1)
#     return options


# def create_dfn():
#     '''Parse command line inputs and input files to create and populate dfnworks class

#     Parameters
#     ----------
#         None

#     Returns
#     -------
#         DFN : object
#             DFN class object populated with information parsed from the command line. Information about DFN class is in dfnworks.py

#     Notes
#     -----
#     None
#     '''

#     options = commandline_options()

#     self.print_log("Command Line Inputs:")
#     self.print_log(options)


#     now = datetime.now()

#     if options.input_file == "":
#         error = "ERROR!!! Input file must be provided.\n"
#         sys.stderr.write(error)
#         self.print_log(error, "error")
#         sys.exit(1)
#     else:

#         self.print_log("--> Reading Input from " + options.input_file)
#     dfnGen_file = None
#     dfnFlow_file = None
#     dfnTrans_file = None

#     self.print_log(f"--> Reading run files from {options.input_file}")
#     with open(options.input_file, "r") as f:
#         for i, line in enumerate(f.readlines()):
#             line = line.rstrip('\n')
#             line = line.split()
#             try:
#                 if "dfnGen" in line:
#                     dfnGen_file = line[1]
#                     self.print_log(f'--> dfnGen input file: {dfnGen_file}' )
#                 elif "dfnFlow" in line:
#                     dfnFlow_file = line[1]
#                     self.print_log(f'--> dfnFlow input file: {dfnFlow_file}' )
#                 elif "dfnTrans" in line:
#                     dfnTrans_file = line[1]
#                     self.print_log(f'--> dfnTrans input file: {dfnTrans_file}' )
#                 elif "dfnFlow" in line:
#                     dfnFlow_file = line[1]
#                     self.print_log(f'--> dfnFlow input file: {dfnFlow_file}' )
#                 elif "dfnTrans" in line:
#                     dfnTrans_file = line[1]
#                     self.print_log('--> dfnTrans input file: ', dfnTrans_file)
#             except:
#                 error = f"Error Reading {options.input_file}\nUnknown line: {line} on line number {i}\n"
#                 sys.stderr.write(error, "error")


#     if not options.path:
#         if not options.path.endswith('/'):
#             options.path += os.sep
#     DFN = DFNWORKS(jobname=options.jobname,
#                    ncpu=options.ncpu,
#                    dfnGen_file=dfnGen_file,
#                    dfnFlow_file=dfnFlow_file,
#                    dfnTrans_file=dfnTrans_file,
#                    prune_file=options.prune_file,
#                    path=options.path,
#                    cell_based_aperture=options.cell)
#     return DFN
