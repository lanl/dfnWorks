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
    Bipartite Graph to Finite-Volume (BiGraFV) algorithm.

    Transforms the bipartite graph representation of a DFN into a
    cell-centered, two-point flux finite-volume representation and writes
    the corresponding PFLOTRAN input files without generating a
    computational mesh. Each fracture vertex is mapped to a control volume
    :math:`\Omega_i` with a single pressure point :math:`\mathbf{x}_i`, and
    each fracture-intersection vertex is mapped to a connection
    :math:`\sigma_{ij}` between the two corresponding control volumes. Each
    fracture that intersects a domain boundary is also assigned one boundary
    helper cell per boundary intersection, and the boundary faces of the
    helper cells are written to one ``.ex`` file per domain face.

    The algorithm steps are:

    1. Read the boundary intersections from ``intersection_list.dat`` with
       :func:`extract_graph_boundaries_from_dfn`.
    2. Construct the control-volume and connection tables with
       :func:`convert_graph_to_data_frames`.
    3. Project each computational face onto the pressure-point connection
       and compute the effective connection area with
       :func:`compute_graph_to_pflotran_geometries`.
    4. Write the six boundary ``.ex`` files with :func:`write_boundary_ex`.
    5. Write the control-volume table to ``cells_filename``. This file is
       used to add cell attributes to VTK output for visualization.
    6. Verify the control volumes, connections, and boundary faces with
       :func:`check_graph_uge`. Any invalid value terminates the run with
       an error.
    7. Write the PFLOTRAN UGE file with :func:`write_graph_uge`.
    8. Write the control-volume permeabilities to ``properties_filename``
       with :func:`dump_h5_file_for_graph_perm`.

    Parameters
    ----------
    self : object
        DFN Class. Fracture polygons, surface areas, apertures, and
        permeabilities must be set.
    G : networkx.Graph or None, optional
        Bipartite graph of the DFN, constructed with
        ``DFN.create_graph("bipartite", inflow, outflow)``. If ``None``, the
        graph is constructed with ``inflow="left"`` and ``outflow="right"``.
        Default is ``None``.

        The ``inflow`` and ``outflow`` used to construct ``G`` do not affect
        the output and do not select the boundaries. BiGraFV omits the
        source and target vertices ``s`` and ``t`` and reads the boundary
        intersections of all six domain faces from ``intersection_list.dat``.
        The faces are restricted with ``selected_boundary_ids``, and the
        PFLOTRAN input file determines which ``.ex`` files carry the
        boundary conditions.
    uge_filename : str, optional
        Name of the PFLOTRAN UGE file. Default is
        ``"full_mesh_vol_area.uge"``.
    intersection_list_path : str, optional
        Path to the dfnWorks ``intersection_list.dat`` file. Default is
        ``"./dfnGen_output/intersection_list.dat"``.
    selected_boundary_ids : list of int or None, optional
        Boundary face ids to retain, e.g., ``[-3, -5]`` for the left and
        right faces. If ``None``, all six faces are retained. Default is
        ``None``.
    cells_filename : str, optional
        Name of the text file for the control-volume table. Default is
        ``"altered_cells_df.dat"``.
    properties_filename : str, optional
        Name of the HDF5 file for the control-volume permeabilities. Default
        is ``"dfn_properties.h5"``.
    boundary_shift : float, optional
        Outward offset :math:`\omega` of each boundary face beyond its
        boundary point, as a fraction of the distance from the fracture
        pressure point. This places every boundary face outside the domain.
        Default is ``0.01``.
    boundary_area_per_dist : float, optional
        Boundary face area per unit distance :math:`R` [m]. Each boundary
        face has area :math:`R\,d`, where :math:`d` is the distance from the
        helper cell to its boundary face. Default is ``1e-2``.
    face_eps : float, optional
        Minimum fractional distance :math:`\varepsilon_t` of a computational
        face from either pressure point. Projected faces closer than
        :math:`\varepsilon_t` are moved to :math:`\varepsilon_t`. Must lie in
        :math:`(0, 0.5)`. Default is ``0.05``.
    geometry_tol : float, optional
        Geometric tolerance [m]. It is the minimum distance between two
        connected pressure points and the tolerance used to identify an
        intersection that coincides with a pressure point. Default is
        ``1e-6``.
    boundary_volume_fraction : float, optional
        Fraction of the fracture volume assigned to each boundary helper
        cell. The fracture control volume retains the remainder. Default is
        ``1e-6``.

    Returns
    -------
    cells_df : pandas.DataFrame
        Control-volume table, including the boundary helper cells.
    conns_df : pandas.DataFrame
        Connection table with columns ``i``, ``j``, ``xp``, ``yp``, ``zp``,
        and ``ahat``.

    Notes
    -----
    All files are written to the current working directory.

    The run terminates with an error before ``G`` is read or modified if
    ``G`` is not the complete bipartite graph from
    ``DFN.create_graph("bipartite", ...)``. The graph ``representation``
    must be ``"bipartite"``, the graph must contain the ``fractures`` and
    ``intersections`` sets, and every fracture ``1`` to ``num_frac`` must be
    present. Pruned or copied graphs are not supported.

    **Boundary treatment**

    The boundary construction is not described in the BiGraFV manuscript
    and is recorded here. Each boundary intersection is treated as follows.

    1. *Boundary intersections.* Each row of ``intersection_list.dat`` with
       a negative second id (``-1`` to ``-6``: top, bottom, left, front,
       right, back) is the intersection of a fracture with a domain face.
       It defines a boundary point :math:`\mathbf{p}_b` on that face and an
       intersection width :math:`w`. The intersections of all six faces are
       read unless ``selected_boundary_ids`` restricts them.
    2. *Boundary helper cell.* Each boundary intersection is assigned one
       helper cell with its pressure point at :math:`\mathbf{p}_b`, on the
       domain face. The helper cell receives a fraction
       ``boundary_volume_fraction`` (default ``1e-6``) of the fracture
       volume, which is removed from the fracture control volume so that
       the total volume is conserved. The helper cell is assigned the
       permeability :math:`k_i` of its fracture. The boundary helper cell
       is added to ensure that a boundary cell is connected to the
       boundary.
    3. *Helper-cell connection.* The helper cell is connected to the
       fracture control volume, whose pressure point :math:`\mathbf{x}_i`
       is the centroid of the final (truncated) fracture polygon. Because
       the intersection coincides with the helper-cell pressure point, the
       computational face is placed at the midpoint of :math:`\mathbf{p}_b`
       and :math:`\mathbf{x}_i`. The two cells share the same permeability,
       so the face location does not affect the transmissibility. The
       connection area is :math:`w\,b_i`, the intersection width times the
       fracture aperture.
    4. *Boundary face.* The ``.ex`` face is offset by ``boundary_shift``
       (:math:`\omega`, default 0.01) beyond :math:`\mathbf{p}_b`, away
       from :math:`\mathbf{x}_i`,

       .. math::

           \mathbf{p}_{ex} = \mathbf{x}_i + (1 + \omega)(\mathbf{p}_b - \mathbf{x}_i),

       so every boundary face lies outside the domain while every point of
       the ``.uge`` lies inside it. The distance from the helper cell to the
       boundary face is :math:`d = \omega \lVert \mathbf{p}_b - \mathbf{x}_i
       \rVert`, and the face area is :math:`A_{ex} = R\,d`, with
       :math:`R` = ``boundary_area_per_dist`` (default ``1e-2`` m). Every
       boundary face therefore has the same conductance per unit
       permeability, :math:`A_{ex}/d = R`, independent of the geometry.

    The boundary face adds a resistance :math:`1/(k_i R)` in series with
    the fracture resistance between the pressure point and the boundary,
    :math:`\lVert \mathbf{p}_b - \mathbf{x}_i \rVert / (k_i\,w\,b_i)`. In
    ``examples/bigrafv_TPL``, the ratio of the two resistances has a median
    of 0.7% and a maximum of 2.9% over 775 boundary connections. The
    contribution is small, but it is part of the reduced model and
    contributes to the uncorrected flow bias and therefore to
    :math:`\alpha_0`.

    Before the ``.uge`` is written, :func:`check_graph_uge` verifies that
    every pressure point and computational face lies inside the domain and
    that every boundary face lies outside it.

    See Also
    --------
    extract_graph_boundaries_from_dfn : Reads the boundary intersections.
    convert_graph_to_data_frames : Constructs the control-volume and connection tables.
    compute_graph_to_pflotran_geometries : Computes the face locations and connection areas.
    write_boundary_ex : Writes one ``.ex`` file per domain face.
    check_graph_uge : Verifies the tables before the UGE file is written.
    write_graph_uge : Writes the PFLOTRAN UGE file.
    dump_h5_file_for_graph_perm : Writes the control-volume permeabilities.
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
