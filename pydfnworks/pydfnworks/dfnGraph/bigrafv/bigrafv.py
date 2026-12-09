from .compute_graph_to_pflotran_geometries import compute_graph_to_pflotran_geometries
from .write_graph_uge import write_graph_uge
from .write_boundary_ex import write_boundary_ex


def bigrafv(self,
            G=None,
            uge_filename="full_mesh_vol_area.uge",
            intersection_list_path="./dfnGen_output/intersection_list.dat",
            selected_boundary_ids=None,
            cells_filename="altered_cells_df.dat",
            properties_filename="dfn_properties.h5",
            boundary_shift=0.01,
            boundary_area_per_dist=1e-2,
            face_eps=0.05,
            geometry_tol=1e-6,
            boundary_volume_fraction=1e-6):
    r"""
    BiGraFV: convert the bipartite graph of a DFN into PFLOTRAN unstructured grid input files.

    Each fracture becomes one PFLOTRAN cell. Each fracture-fracture
    intersection becomes one connection. Every fracture that touches a
    domain boundary gets a small helper cell, and the helper cells are
    written to one ``.ex`` file per domain face.

    The pipeline runs these steps in order:

    1. Read boundary rows from ``intersection_list.dat`` with
       :func:`extract_graph_boundaries_from_dfn`.
    2. Build the cell and connection tables with
       :func:`convert_graph_to_data_frames`.
    3. Place the PFLOTRAN face points and scale the face areas with
       :func:`compute_graph_to_pflotran_geometries`.
    4. Write the six boundary ``.ex`` files with :func:`write_boundary_ex`.
    5. Write the cell table to ``cells_filename``. This file is used to add
       cell attributes to VTK output for visualization.
    6. Check the cells, connections and ``.ex`` faces with
       :func:`check_graph_uge`. Any invalid value exits with an error.
    7. Write the PFLOTRAN UGE file with :func:`write_graph_uge`.
    8. Write cell permeabilities to ``properties_filename`` with
       :func:`dump_h5_file_for_graph_perm`.

    Parameters
    ----------
    self : object
        DFN Class. Fracture centers, surface areas, apertures and
        permeabilities must be set on it.
    G : networkx.Graph or None, optional
        Bipartite graph of the DFN, made with
        ``DFN.create_graph("bipartite", inflow, outflow)``. If ``None``, it
        is built with ``inflow="left"`` and ``outflow="right"``. Default is
        ``None``.

        The ``inflow`` and ``outflow`` used to build ``G`` do not change the
        output and do not select boundaries. BiGraFV skips the ``s`` and
        ``t`` nodes and reads the boundary rows for all six faces from
        ``intersection_list.dat``. Use ``selected_boundary_ids`` to limit
        the faces, and the PFLOTRAN input file to choose which ``.ex`` files
        carry the boundary conditions.
    uge_filename : str, optional
        Name of the PFLOTRAN UGE file to write.
        Default is ``"full_mesh_vol_area.uge"``.
    intersection_list_path : str, optional
        Path to the dfnWorks ``intersection_list.dat`` file.
        Default is ``"./dfnGen_output/intersection_list.dat"``.
    selected_boundary_ids : list of int or None, optional
        Boundary face ids to keep, e.g. ``[-3, -5]`` for the left and right
        faces only. If ``None``, all six faces are kept. Default is ``None``.
    cells_filename : str, optional
        Name of the text file the cell table is written to.
        Default is ``"altered_cells_df.dat"``.
    properties_filename : str, optional
        Name of the HDF5 file the cell permeabilities are written to.
        Default is ``"dfn_properties.h5"``.
    boundary_shift : float, optional
        How far each ``.ex`` face point is moved outward past its boundary
        helper cell, as a fraction of the distance from the parent cell
        center. This places the ``.ex`` faces outside the domain. Default is
        ``0.01``.
    boundary_area_per_dist : float, optional
        Face area per unit distance [m] for the ``.ex`` faces. Each face
        gets area ``boundary_area_per_dist * d``, where ``d`` is the
        distance from the helper cell to its face point. Default is
        ``1e-2``.
    face_eps : float, optional
        How close, as a fraction of the connection length, a ``.uge`` face
        point may get to either cell center. Face points closer than this
        are moved out to ``face_eps``. Must be between 0 and 0.5.
        Default is ``0.05``.
    geometry_tol : float, optional
        Geometric tolerance [m]: the smallest allowed distance between two
        connected cell centers, and the tolerance for a graph node that
        sits on a cell center. Default is ``1e-6``.
    boundary_volume_fraction : float, optional
        Fraction of its parent cell's volume given to each boundary helper
        cell. The parent keeps the rest. Default is ``1e-6``.

    Returns
    -------
    cells_df : pandas.DataFrame
        Cell table, including the boundary helper cells.
    conns_df : pandas.DataFrame
        Connection table with columns ``i``, ``j``, ``xp``, ``yp``, ``zp``
        and ``ahat``.

    Notes
    -----
    All files are written to the current working directory.

    Logs an error and exits before anything else if ``G`` is not the full
    bipartite graph from ``DFN.create_graph("bipartite", ...)``: its
    ``representation`` must be ``"bipartite"``, it must have the
    ``fractures`` and ``intersections`` sets, and it must contain every
    fracture ``1`` to ``num_frac``. Pruned or copied graphs are not
    supported.

    **Boundary treatment**

    The boundary construction is recorded here and on the BiGraFV page of
    the documentation. Every boundary intersection is handled the same way:

    1. *Boundary rows.* Each row of ``intersection_list.dat`` whose second
       id is negative (``-1`` to ``-6``: top, bottom, left, front, right,
       back) is the intersection of fracture ``f1`` with a domain face. It
       has a boundary point :math:`P` on that face and an intersection
       length :math:`w`. All six faces are read, unless
       ``selected_boundary_ids`` limits them.
    2. *Helper cell.* Each boundary row gets one helper cell located at
       :math:`P`, exactly on the domain face. It holds
       ``boundary_volume_fraction`` (default ``1e-6``) of the parent
       fracture's volume, which is taken from the parent so the total
       volume is unchanged. It has the parent fracture's permeability
       :math:`k`.
    3. *Helper-fracture connection.* The helper cell is connected to its
       fracture cell (center :math:`X_1`, the polygon centroid). The face
       point is the midpoint of :math:`P` and :math:`X_1`. Because the
       helper cell has the fracture's permeability, the face position does
       not change the flow. The face area is :math:`w\,b`, the
       intersection length times the fracture aperture :math:`b`.
    4. *Boundary face* (``.ex``). The face point is placed
       ``boundary_shift`` (:math:`\omega`, default 1 %) past :math:`P`, on
       the side away from :math:`X_1`:
       :math:`P_{ex} = X_1 + (1 + \omega)(P - X_1)`. It is always outside
       the domain, while every ``.uge`` point is inside it. Its distance
       from the helper cell is :math:`d = \omega |P - X_1|`, and its area is
       :math:`A_{ex} = R\,d` with :math:`R` = ``boundary_area_per_dist``
       (default ``1e-2`` m). The conductance of every boundary face is
       therefore :math:`k A_{ex} / d = k R`, whatever the geometry.
    5. *Why the area scales with* :math:`d`. A fixed area (formerly
       1000 m\ :sup:`2`) on faces this close to the helper cell makes the
       boundary connection far too strong: the outflow is quantised and
       solute piles up in the helper cells.

    The boundary face adds a resistance :math:`1 / (k R)` in series with
    the fracture's resistance from its center to the boundary,
    :math:`|P - X_1| / (k\,w\,b)`. In ``examples/bigrafv_TPL`` the ratio
    of the two has a median of 0.7 % and a maximum of 2.9 % over the 775
    boundary connections. It is small, but it is part of the model and
    adds to the uncorrected flow bias.

    ``check_graph_uge`` checks before the ``.uge`` is written that every
    helper cell, cell center and ``.uge`` face point is inside the domain
    and every ``.ex`` face point is outside it.

    See Also
    --------
    extract_graph_boundaries_from_dfn : Reads boundary rows from ``intersection_list.dat``.
    convert_graph_to_data_frames : Builds the cell and connection tables.
    compute_graph_to_pflotran_geometries : Computes PFLOTRAN face points and areas.
    write_boundary_ex : Writes one ``.ex`` file per domain face.
    check_graph_uge : Checks the tables before the UGE file is written.
    write_graph_uge : Writes the PFLOTRAN UGE file.
    dump_h5_file_for_graph_perm : Writes cell permeabilities to HDF5.
    """
    self.print_log("\n--> BiGraFV: Starting")

    if G is None:
        self.print_log("--> No graph given, building the bipartite graph "
                       "(inflow and outflow do not affect BiGraFV)")
        G = self.create_graph("bipartite", inflow="left", outflow="right")

    # G must be the full bipartite graph: one node per fracture plus the
    # intersection nodes. Checked before anything reads or changes G.
    representation = G.graph.get('representation')
    if representation != 'bipartite':
        self.print_log(
            f"Error. BiGraFV needs the bipartite graph of the DFN, but G is a "
            f"'{representation}' graph. Build it with "
            "DFN.create_graph('bipartite', inflow, outflow).", 'error')
    missing = [i for i in range(1, self.num_frac + 1) if i not in G]
    if not hasattr(G, 'fractures') or not hasattr(G, 'intersections') or missing:
        detail = (f"it is missing {len(missing)} of {self.num_frac} fractures "
                  f"(e.g. {missing[:5]})" if missing else
                  "it has no 'fractures' and 'intersections' sets")
        self.print_log(
            f"Error. BiGraFV needs the full bipartite graph from "
            f"DFN.create_graph('bipartite', inflow, outflow), but {detail}. "
            "Pruned or copied graphs are not supported.", 'error')

    if not 0.0 < face_eps < 0.5:
        self.print_log(f"Error. face_eps = {face_eps} must be between 0 and 0.5.", 'error')
    if not geometry_tol > 0.0:
        self.print_log(f"Error. geometry_tol = {geometry_tol} must be > 0.", 'error')

    boundaries_df = self.extract_graph_boundaries_from_dfn(
        G,
        intersection_list_path=intersection_list_path,
        selected_boundary_ids=selected_boundary_ids)
    self.print_log(f"--> Boundary connections found: {len(boundaries_df)}")

    cells_df, conns_df = self.convert_graph_to_data_frames(
        G,
        boundaries_df,
        boundary_volume_fraction=boundary_volume_fraction)
    n_boundary = int((cells_df["row_type"] == "boundary").sum())
    self.print_log(f"--> Cells: {len(cells_df)} "
                   f"({len(cells_df) - n_boundary} fracture, {n_boundary} boundary)")
    self.print_log(f"--> Connections: {len(conns_df)}")

    conns_df = compute_graph_to_pflotran_geometries(cells_df,
                                                    conns_df,
                                                    face_eps=face_eps,
                                                    geometry_tol=geometry_tol)

    boundary_rows = write_boundary_ex(cells_df,
                                      boundary_shift=boundary_shift,
                                      boundary_area_per_dist=boundary_area_per_dist)
    self.print_log("--> Wrote boundary files boundary_*.ex")

    cells_df.to_csv(cells_filename, sep=" ", index=False)
    self.print_log(f"--> Wrote {cells_filename}")

    self.check_graph_uge(cells_df, conns_df, boundary_rows, geometry_tol=geometry_tol)
    write_graph_uge(cells_df, conns_df, uge_filename)
    self.print_log(f"--> Wrote {uge_filename}")

    self.dump_h5_file_for_graph_perm(cells_df, filename=properties_filename)
    self.print_log(f"--> Wrote {properties_filename}")

    self.print_log("--> BiGraFV: Complete\n")
    return cells_df, conns_df
