import os, sys
from pydfnworks.general.logging import local_print_log, print_log


def setup_output_dir(output_dir, jobname):
    """ Create ECPM output directory

    Parameters
    ----------------
        output_dir : string
            relative path name of output directory.

        jobname : string
            name of job 

    Returns
    ------------
        filenames : dict
            Dictionary of h5 filenames 

    Notes
    ------------
        The name is combined with DFN.jobname to be an absolute path DFN.jobname + / + output_dir
    """
    output_dir = jobname + os.sep + output_dir

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        os.chdir(output_dir)
    filenames = {
        "mapdfn": output_dir + '/mapdfn.h5',
        'isotropic_k': output_dir + '/isotropic_k.h5',
        'anisotropic_k': output_dir + '/anisotropic_k.h5',
        'tortuosity': output_dir + '/tortuosity.h5',
        'porosity': output_dir + '/porosity.h5',
        'materials': output_dir + '/materials.h5'
    }

    return filenames


def setup_domain(domain, domain_center, cell_size):
    """ Initialize domain and discretization

    Parameters
    -----------------
        domain : dictionary
            Domain size in x, y, z from DFN object
        
        domain_center : list
            List of points
        
        cell_size : float
            Hexahedron cell size

    Returns
    -----------------
        origin : list 
            min_x, min_y, min_z values of domain
        
        nx : int
            Number of cells in x direction 
        
        ny : int
            Number of cells in y direction
        
        nz : int
            Number of cells in z direction 
        
        num_cells : int 
            Total number of cells in the domain

    Notes
    -----------------
        Does not work for non-integer cells size
    
    
    
    """
    origin = [-1 * domain['x'] / 2, -1 * domain['y'] / 2, -1 * domain['z'] / 2]
    h5origin = [
        origin[0] + domain_center[0], origin[1] + domain_center[1],
        origin[2] + domain_center[2]
    ]

    # Origin of area to map in DFN domain coordinates (0,0,0 is center of DFN)
    [nx, ny, nz] = [
        int(domain['x'] / cell_size),
        int(domain['y'] / cell_size),
        int(domain['z'] / cell_size)
    ]

    num_cells = nx * ny * nz

    if domain['x'] % cell_size + domain['y'] % cell_size + domain[
            'z'] % cell_size > 0:
        error_msg = f"Error: The cell size you've specified, {cell_size} m, does not evenly divide the domain. Domain size: {domain['x']} x {domain['y']} x {domain['z']} m^3."
        local_print_log(error_msg, 'error')
        sys.exit(1)
    local_print_log("Domain")
    local_print_log(
        f"--> {'Domain size':<26}: {domain['x']} x {domain['y']} x {domain['z']} m")
    local_print_log(f"--> {'Domain center':<26}: {list(domain_center)}")
    local_print_log(
        f"--> {'Grid':<26}: {nx} x {ny} x {nz} cells ({num_cells} total)")
    local_print_log(f"--> {'Grid origin (h5 files)':<26}: {h5origin}\n")
    return origin, h5origin, nx, ny, nz, num_cells
