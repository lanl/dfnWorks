'''
   mapdfn_tag_cells.py

   Identify the fractures that cross each cell of the ECPM grid, from the
   fracture normals, centers, and radii.

   Dependencies: transformations.py copyright Christoph Gohlke and UC Regents

   Authors: Emily Stein (ergiamb@sandia.gov)
            Kris Kuhlman (klkuhl@sandia.gov)
            Applied Systems Analysis and Research, 8844
            Sandia National Laboratories

   Date: 07/13/18
   SAND Number: SAND2018-7604 O

   Modified by Teresa Portone (tporton@sandia.gov) Dec 1, 2021 to have porosity() take
   list of apertures instead of aperture filename. readApertures() method added.

   Modified by Rosie Leone (rleone@sandia.gov) Dec 16, 2021 to have permAniso() apply a stair step correction factor to the ECPM when conditional set to True

    Modified by Jeffrey Hyman 

'''

import time
import numpy as np
import itertools
import pydfnworks.dfnGen.meshing.mapdfn_ecpm.transformations as tr
from pydfnworks.general.logging import local_print_log, print_log


def get_corner(origin, i, j, k, cell_size):
    """ Returns the x,y,z corners of a hex cell

    Parameters
    ---------------
        origin : list
            min x,y,z corner of domain
        
        i : int
            x index
        
        j : int
            y index
        
        k : int
            z index
        
        cell_size : float
            hex cell size 

    Returns
    ---------------
        corner : list
            list of 8 corners of the hex cell
    
    Notes
    ---------------
        None
    
    """
    corner = [[
        origin[0] + i * cell_size, origin[1] + j * cell_size,
        origin[2] + k * cell_size
    ],
              [
                  origin[0] + (i + 1) * cell_size, origin[1] + j * cell_size,
                  origin[2] + k * cell_size
              ],
              [
                  origin[0] + (i + 1) * cell_size,
                  origin[1] + (j + 1) * cell_size, origin[2] + k * cell_size
              ],
              [
                  origin[0] + i * cell_size, origin[1] + (j + 1) * cell_size,
                  origin[2] + k * cell_size
              ],
              [
                  origin[0] + i * cell_size, origin[1] + j * cell_size,
                  origin[2] + (k + 1) * cell_size
              ],
              [
                  origin[0] + (i + 1) * cell_size, origin[1] + j * cell_size,
                  origin[2] + (k + 1) * cell_size
              ],
              [
                  origin[0] + (i + 1) * cell_size,
                  origin[1] + (j + 1) * cell_size,
                  origin[2] + (k + 1) * cell_size
              ],
              [
                  origin[0] + i * cell_size, origin[1] + (j + 1) * cell_size,
                  origin[2] + (k + 1) * cell_size
              ]]
    return corner


def mapdfn_tag_cells(self, origin, num_cells, nx, ny, nz, cell_size):
    """ Identify intersecting fractures for each cell of the ECPM domain.
    Extent of ECPM domain is determined by nx,ny,nz, and d (see below).
    ECPM domain can be smaller than the DFN domain.
    A cell is tagged with a fracture when the cell center lies within the
    fracture radius (measured in the fracture plane) and the fracture plane
    separates the cell corners.

    Parameters
    -----------------
        self : dfnWorks object

        origin : list 
            [x,y,z] float coordinates of lower left front corner of DFN domain
        
        num_cells : int
            Number of cells in the domain 
        
        nx : int
            number of cells in x in ECPM domain
        
        ny : int 
            number of cells in y in ECPM domain
        
        nz : int 
            number of cells in z in ECPM domain
        
        cell_size : float 
            discretization length in ECPM domain
        
    Returns
    --------------
        cell_fracture_id : dict
            Dictionary num_cells long. Keys: cell number, Entries: List of the fractures that intersect that cell

    Notes
    ------------
        None

    """
    self.print_log("** Tagging cells that intersect fractures **")

    # creat dictionary
    index_list = range(num_cells)
    cell_fracture_id = {key: [] for key in index_list}
    t0 = time.time()
    mod = max(1, int(self.num_frac / 10))
    for ifrac in range(self.num_frac):
        if ifrac % mod == 0 and ifrac > 0:
            self.print_log(
                f'--> {100 * ifrac / self.num_frac:3.0f}% ({ifrac} of {self.num_frac} fractures, {time.time() - t0:0.1f} s)'
            )
        normal = self.normal_vectors[ifrac]
        translation = self.centers[ifrac]
        xrad = self.radii[ifrac][0]
        yrad = self.radii[ifrac][1]
        #calculate rotation matrix for use later in rotating coordinates of nearby cells
        direction = np.cross([0, 0, 1], normal)
        #cosa = np.dot([0,0,1],normal)/(np.linalg.norm([0,0,1])*np.linalg.norm(normal)) #frobenius norm = length
        #above evaluates to normal[2], so:
        angle = np.arccos(np.clip(normal[2], -1.0, 1.0))  # everything is in radians
        if np.linalg.norm(direction) < 1e-12:
            # horizontal fracture (normal = +/- z): the rotation axis is
            # undefined, and the fracture is already in the xy plane. The
            # identity keeps |z| and the in-plane radius, which is all the
            # tagging test uses.
            M = np.eye(4)
        else:
            M = tr.rotation_matrix(angle, direction)
        #find fracture in domain coordinates so can look for nearby cells
        # This can be rebuilt using the polygon boundary

        max_rad = max(xrad, yrad)
        x1 = translation[0] - max_rad
        x2 = translation[0] + max_rad
        y1 = translation[1] - max_rad
        y2 = translation[1] + max_rad
        z1 = translation[2] - max_rad
        z2 = translation[2] + max_rad

        #find indices of nearby cells so don't have to check all of them!
        i1 = max(0, int((x1 - origin[0]) / cell_size))  #round down
        i2 = min(nx, int((x2 - origin[0]) / cell_size + 1))  #round up
        j1 = max(0, int((y1 - origin[1]) / cell_size))
        j2 = min(ny, int((y2 - origin[1]) / cell_size + 1))
        k1 = max(0, int((z1 - origin[2]) / cell_size))
        k2 = min(nz, int((z2 - origin[2]) / cell_size + 1))

        # use itertools generator
        index_set = itertools.product(range(k1, k2), range(j1, j2),
                                      range(i1, i2))
        for k, j, i in index_set:
            # Bounding box check
            # check if cell center is inside radius of fracture
            center = [
                origin[0] + i * cell_size + 0.5 * cell_size,
                origin[1] + j * cell_size + 0.5 * cell_size,
                origin[2] + k * cell_size + 0.5 * cell_size
            ]
            if x1 < center[0] < x2 and y1 < center[1] < y2 and z1 < center[
                    2] < z2:
                local_center = center - translation
                #rotate cell center coordinates to xyz of fracture
                rotate_center = np.dot(local_center, M[:3, :3])
                #calculate r^2 of cell center in xy of fracture (fracture lies in z=0 plane)
                rsq_cell = np.square(rotate_center[0]) + np.square(
                    rotate_center[1])
                if rsq_cell < np.square(xrad):
                    #center is in radius, so check if fracture intersects cell
                    #find z of cell corners in xyz of fracture
                    corners = get_corner(origin, i, j, k, cell_size)
                    max_z = 0.
                    min_z = 0.
                    for corner in corners:
                        rotate_corner = np.dot(corner - translation, M[:3, :3])
                        if rotate_corner[2] > max_z:
                            max_z = rotate_corner[2]
                        elif rotate_corner[2] < min_z:
                            min_z = rotate_corner[2]
                        #and store min and max values of z at corners
                        if min_z < 0 and max_z > 0:  #fracture lies in z=0 plane
                            #  fracture intersects that cell
                            index = i + nx * j + nx * ny * k
                            #   store number of fractures that intersect cell
                            cell_fracture_id[index].append(ifrac)
                            # break the corner for loop, we done here.
                            break

    tnow = time.time() - t0
    counts = np.array([len(fracs) for fracs in cell_fracture_id.values()])
    tagged_fracs = set()
    for fracs in cell_fracture_id.values():
        tagged_fracs.update(fracs)
    self.print_log(
        f"--> {'Fracture-cell pairs':<26}: {counts.sum()} in {np.count_nonzero(counts)} cells (max {counts.max() if len(counts) else 0} fractures in one cell)"
    )
    self.print_log(
        f"--> {'Fractures mapped':<26}: {len(tagged_fracs)} of {self.num_frac}")
    if len(tagged_fracs) < self.num_frac:
        self.print_log(
            f"--> Warning: {self.num_frac - len(tagged_fracs)} fractures tag no cells (smaller than the cell size or outside the grid)",
            'warning')
    self.print_log(
        f'** Tagging complete. Time required : {tnow:0.2f} seconds **\n')
    return cell_fracture_id
