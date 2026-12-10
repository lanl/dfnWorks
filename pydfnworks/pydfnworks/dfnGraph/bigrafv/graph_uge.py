import numpy as np
import pandas as pd


def make_connection_data_frame(self, G):
    r"""
    Construct the interior connection table from the bipartite graph.

    Each fracture-intersection vertex adjacent to exactly two fracture
    vertices (and to neither the source nor the target vertex) defines one
    connection :math:`\sigma_{ij}`. An effective connection aperture
    :math:`b_{A,ij}` is defined such that the finite-volume connection
    reproduces the hydraulic resistance of the two original fracture-side
    segments under the parallel-plate relation :math:`k = b^2/12`,

    .. math::

        b_{A,ij} = \frac{\ell_i/b_i^2 + \ell_j/b_j^2}{\ell_i/b_i^3 + \ell_j/b_j^3},
        \qquad A_{ij} = b_{A,ij}\, w_{ij},

    where :math:`b_i` and :math:`b_j` are the fracture apertures,
    :math:`\ell_i` and :math:`\ell_j` are the distances from the pressure
    points to the physical intersection :math:`\mathbf{g}_{ij}`, and
    :math:`w_{ij}` is the intersection width.

    Parameters
    ----------
    self : object
        DFN Class.
    G : networkx.Graph
        Bipartite graph of the DFN. Fracture vertices require the
        ``aperture`` and ``center`` attributes (``center`` is set by
        :func:`make_cell_data_frame`). Intersection vertices require the
        ``x``, ``y``, ``z``, and ``length`` attributes.

    Returns
    -------
    pandas.DataFrame
        Connection table with columns ``i``, ``j``, ``xc``, ``yc``, ``zc``,
        and ``area``, where ``(xc, yc, zc)`` is the physical intersection
        :math:`\mathbf{g}_{ij}` and ``area`` is :math:`A_{ij}`.

    Notes
    -----
    The effective hydraulic area is also stored on the graph as
    ``G.nodes[u]['area']`` for each intersection vertex ``u``.

    The run terminates with an error if :func:`make_cell_data_frame` has not
    been called (the fracture vertices have no ``center``), if an aperture
    is zero or negative, or if :math:`b_{A,ij}` is undefined because both
    pressure points coincide with the intersection
    (:math:`\ell_i = \ell_j = 0`).
    """
    conns = []
    for u in G.intersections:
        frac_list = list(G.neighbors(u))
        if len(frac_list) != 2:
            continue

        frac1, frac2 = frac_list
        if frac1 in ('s', 't') or frac2 in ('s', 't'):
            continue

        for frac in (frac1, frac2):
            if 'center' not in G.nodes[frac]:
                self.print_log(
                    f"Error. Fracture {frac} has no 'center' attribute. "
                    "Run make_cell_data_frame before make_connection_data_frame.",
                    'error')

        b1 = float(G.nodes[frac1]['aperture'])
        b2 = float(G.nodes[frac2]['aperture'])

        X1 = np.asarray(G.nodes[frac1]['center'], dtype=float)
        X2 = np.asarray(G.nodes[frac2]['center'], dtype=float)

        x = float(G.nodes[u]['x'])
        y = float(G.nodes[u]['y'])
        z = float(G.nodes[u]['z'])
        gn = np.array([x, y, z], dtype=float)

        l1 = np.linalg.norm(gn - X1)
        l2 = np.linalg.norm(X2 - gn)

        if b1 <= 0.0 or b2 <= 0.0:
            self.print_log(
                f"Error. Zero or negative aperture on fracture {frac1} ({b1}) or "
                f"{frac2} ({b2}) at intersection {u}.", 'error')

        numerator = l1 / b1**2 + l2 / b2**2
        denominator = l1 / b1**3 + l2 / b2**3
        if denominator == 0.0:
            self.print_log(
                f"Error. Division by zero computing the aperture of intersection {u} "
                f"between fractures {frac1} and {frac2}: both fracture centers are at "
                "the intersection point (l1 = l2 = 0).", 'error')
        b_area = numerator / denominator

        width = float(G.nodes[u]['length'])
        area = width * b_area

        G.nodes[u]['area'] = area
        conns.append((frac1, frac2, x, y, z, area))

    conns_df = pd.DataFrame(conns, columns=["i", "j", "xc", "yc", "zc", "area"])
    return conns_df


def add_boundary_nodes_as_conns(self, G, altered_cells_df, conns_df, boundaries_df):
    r"""
    Append the boundary connections to the interior connection table.

    Each boundary intersection connects a boundary helper cell from
    :func:`add_boundary_nodes_as_cells` to its fracture control volume. The
    intersection coincides with the helper-cell pressure point, so
    :func:`compute_graph_to_pflotran_geometries` places the computational
    face at the midpoint of the two pressure points. The helper cell has
    the permeability of its fracture, so the face location does not affect
    the transmissibility. The connection area is the intersection width
    times the fracture aperture, :math:`w\,b_i`.

    Parameters
    ----------
    self : object
        DFN Class.
    G : networkx.Graph
        Bipartite graph of the DFN. Fracture vertices require the
        ``aperture`` attribute.
    altered_cells_df : pandas.DataFrame
        Control-volume table with the fracture control volumes and the
        boundary helper cells, from :func:`add_boundary_nodes_as_cells`.
        Helper cells have ``row_type == "boundary"``.
    conns_df : pandas.DataFrame
        Interior connection table from :func:`make_connection_data_frame`.
    boundaries_df : pandas.DataFrame
        Boundary intersection table from
        :func:`extract_graph_boundaries_from_dfn`, with columns ``neg_id``,
        ``id``, ``x``, ``y``, ``z``, and ``length``.

    Returns
    -------
    pandas.DataFrame
        Connection table with the interior connections followed by the
        boundary connections, with columns ``i``, ``j``, ``xc``, ``yc``,
        ``zc``, and ``area``.
    """
    boundaries_df_copy = boundaries_df.copy()
    altered_cells_df_copy = altered_cells_df.copy()
    conns_df_copy = conns_df.copy()

    # keep the original geometry so rows can be matched to helper cells later
    boundaries_df_copy['x_orig'] = boundaries_df_copy['x']
    boundaries_df_copy['y_orig'] = boundaries_df_copy['y']
    boundaries_df_copy['z_orig'] = boundaries_df_copy['z']
    boundaries_df_copy['length_orig'] = boundaries_df_copy['length']

    # connection area = boundary intersection length x fracture aperture
    for i in range(1, self.num_frac + 1):
        if i in boundaries_df_copy['id'].values:
            mask = boundaries_df_copy['id'] == i
            boundaries_df_copy.loc[mask, "length"] *= G.nodes[i]['aperture']

    boundary_cells = altered_cells_df_copy.loc[
        altered_cells_df_copy['row_type'] == 'boundary',
        ['id', 'parent_cell_id', 'neg_id', 'x', 'y', 'z', 'orig_length']
    ].rename(columns={'id': 'altered_id'})

    merged = boundaries_df_copy.merge(
        boundary_cells,
        left_on=['neg_id', 'x_orig', 'y_orig', 'z_orig', 'length_orig'],
        right_on=['neg_id', 'x', 'y', 'z', 'orig_length'],
        how='left',
        validate='one_to_one')

    new_conns = merged.rename(columns={
        'altered_id': 'i',
        'id': 'j',
        'x_x': 'xc',
        'y_x': 'yc',
        'z_x': 'zc',
        'length': 'area'
    })[['i', 'j', 'xc', 'yc', 'zc', 'area']]

    conns_df_updated = pd.concat([conns_df_copy, new_conns], ignore_index=True)
    return conns_df_updated


def polygon_centroid(points):
    """
    Compute the area-weighted centroid of a planar polygon.

    Parameters
    ----------
    points : numpy.ndarray
        Ordered polygon vertices, with shape ``(n, 3)``.

    Returns
    -------
    numpy.ndarray or None
        Centroid ``[x, y, z]``, or ``None`` if the polygon has zero area.
    """
    p0 = points[0]
    centroid = np.zeros(3)
    total_area = 0.0
    for k in range(1, len(points) - 1):
        area = 0.5 * np.linalg.norm(np.cross(points[k] - p0, points[k + 1] - p0))
        centroid += area * (p0 + points[k] + points[k + 1]) / 3.0
        total_area += area
    if total_area == 0.0:
        return None
    return centroid / total_area


def make_cell_data_frame(self, G):
    r"""
    Construct the fracture control-volume table, with one control volume
    per fracture.

    The control-volume size is the fracture surface area times the
    aperture, and the pressure point :math:`\mathbf{x}_i` is the
    area-weighted centroid of the final (truncated) fracture polygon. Both
    are also stored on the graph as ``G.nodes[i]['volume']`` and
    ``G.nodes[i]['center']``.

    Parameters
    ----------
    self : object
        DFN Class. ``surface_area``, ``aperture``, ``polygons``, and
        ``num_frac`` must be set. If ``polygons`` is not loaded, it is read
        from ``dfnGen_output/polygons.dat``.
    G : networkx.Graph
        Bipartite graph of the DFN. Fracture ``i`` (1-based) must be the
        vertex ``G.nodes[i]``.

    Returns
    -------
    pandas.DataFrame
        Control-volume table with columns ``id``, ``x``, ``y``, ``z``, and
        ``volume``.

    Notes
    -----
    This function sets ``self.volume`` on the DFN object.

    The pre-truncation fracture center (``self.centers``, from
    ``translations.dat``) is not used, because for a truncated fracture it
    can lie outside both the fracture and the domain. The centroid of a
    truncated polygon always lies inside the fracture and the domain, which
    satisfies the partition condition of a valid TPFA mesh and ensures that
    every boundary ``.ex`` face lies outside the domain. The run terminates
    with an error if a polygon has zero area.
    """
    self.volume = self.surface_area * self.aperture

    # Cell centers are the centroids of the final (truncated) fracture polygons.
    # self.centers holds the pre-truncation translations, which can lie outside
    # the domain for truncated fractures, so they are not used here.
    if not isinstance(self.polygons, dict) or len(self.polygons) != self.num_frac:
        self.grab_polygon_data()

    for i in range(1, self.num_frac + 1):
        G.nodes[i]['volume'] = self.volume[i - 1]
        center = polygon_centroid(self.polygons[f'fracture-{i}'])
        if center is None:
            self.print_log(
                f"Error. Fracture {i} polygon has zero area, so its cell center "
                "cannot be computed. Check dfnGen_output/polygons.dat.", 'error')
        G.nodes[i]['center'] = center

    cells = []
    for i in range(1, self.num_frac + 1):
        x, y, z = G.nodes[i]['center'][:3]
        cells.append((i, x, y, z, G.nodes[i]['volume']))

    cells_df = pd.DataFrame(cells, columns=["id", "x", "y", "z", "volume"])
    return cells_df


def add_boundary_nodes_as_cells(self, G, cells_df, boundaries_df,
                                boundary_volume_fraction=1e-6):
    """
    Add one boundary helper cell per boundary intersection while
    conserving the total volume.

    Each helper cell receives a fraction ``boundary_volume_fraction`` of
    the original volume of its fracture control volume. The same total is
    removed from the fracture control volume, so the fracture and its
    helper cells sum to the original volume.

    Parameters
    ----------
    self : object
        DFN Class.
    G : networkx.Graph
        Bipartite graph of the DFN. Not used; retained so that all BiGraFV
        functions share the same arguments.
    cells_df : pandas.DataFrame
        Fracture control-volume table from :func:`make_cell_data_frame`.
    boundaries_df : pandas.DataFrame
        Boundary intersection table from
        :func:`extract_graph_boundaries_from_dfn`, with columns ``neg_id``,
        ``id``, ``x``, ``y``, ``z``, and ``length``.
    boundary_volume_fraction : float, optional
        Fraction of the original fracture volume assigned to each helper
        cell. The fracture control volume retains
        ``1 - boundary_volume_fraction * n_boundary`` of its volume.
        Default is ``1e-6``.

    Returns
    -------
    pandas.DataFrame
        Control-volume table with the fracture control volumes (reduced
        volumes) followed by the helper cells. The additional columns are
        ``row_type`` (``"internal"`` or ``"boundary"``), ``parent_cell_id``,
        ``boundary_index``, ``neg_id``, and ``orig_length``. The ``id``
        column is renumbered 1, 2, 3, ...

    Notes
    -----
    The run terminates with an error if a fracture control volume would be
    left with zero or negative volume
    (``boundary_volume_fraction * n_boundary >= 1``), or if a fracture
    control volume and its helper cells do not sum to the original volume
    (absolute tolerance ``1e-9``).
    """
    boundaries_df_copy = boundaries_df.copy()
    cells_df_copy = cells_df.copy()

    # metadata columns; NaN on fracture cells
    cells_df_copy["row_type"] = "internal"
    cells_df_copy["parent_cell_id"] = np.nan
    cells_df_copy["boundary_index"] = np.nan
    cells_df_copy["orig_length"] = np.nan

    # metadata on boundary rows, saved before 'length' is overwritten with volume
    boundaries_df_copy["row_type"] = "boundary"
    boundaries_df_copy["parent_cell_id"] = boundaries_df_copy["id"]
    boundaries_df_copy["boundary_index"] = boundaries_df_copy["neg_id"]
    boundaries_df_copy["orig_length"] = boundaries_df_copy["length"]

    cell_volume_map = cells_df_copy.set_index("id")["volume"].to_dict()

    for i in boundaries_df_copy["id"].unique():
        mask = boundaries_df_copy["id"] == i
        n_additions = int(mask.sum())

        volume_original = float(cell_volume_map[i])

        if boundary_volume_fraction * n_additions >= 1.0:
            self.print_log(
                f"Error. Cell {i} has {n_additions} boundary connections, so "
                f"boundary_volume_fraction = {boundary_volume_fraction} leaves it with "
                f"{1.0 - boundary_volume_fraction * n_additions:.3g} of its volume. "
                f"boundary_volume_fraction must be less than {1.0 / n_additions:.3g}.",
                'error')

        # parent keeps what is left after each helper cell takes boundary_volume_fraction
        parent_volume = volume_original * (1.0 - boundary_volume_fraction * n_additions)
        cells_df_copy.loc[cells_df_copy["id"] == i, "volume"] = parent_volume

        boundary_volume = volume_original * boundary_volume_fraction
        boundaries_df_copy.loc[mask, "length"] = boundary_volume

        new_total = parent_volume + boundaries_df_copy.loc[mask, "length"].sum()
        if not np.isclose(new_total, volume_original, atol=1e-9):
            self.print_log(
                f"Error. Volume not conserved for cell {i} when adding boundary cells "
                f"(original {volume_original:.6e}, new {new_total:.6e})", 'error')

    altered_cells_df = pd.concat([
        cells_df_copy,
        boundaries_df_copy.rename(columns={'length': 'volume'})
    ]).reset_index(drop=True)

    altered_cells_df['id'] = altered_cells_df.index + 1
    return altered_cells_df


def convert_graph_to_data_frames(self, G, boundaries_df, boundary_volume_fraction=1e-6):
    """
    Construct the control-volume and connection tables from the bipartite
    graph.

    The tables are constructed in the following order:

    1. Fracture control volumes with :func:`make_cell_data_frame`.
    2. Interior connections with :func:`make_connection_data_frame`.
    3. Boundary helper cells with :func:`add_boundary_nodes_as_cells`.
    4. Boundary connections with :func:`add_boundary_nodes_as_conns`.

    Parameters
    ----------
    self : object
        DFN Class.
    G : networkx.Graph
        Bipartite graph of the DFN.
    boundaries_df : pandas.DataFrame
        Boundary intersection table from
        :func:`extract_graph_boundaries_from_dfn`.
    boundary_volume_fraction : float, optional
        Passed to :func:`add_boundary_nodes_as_cells`. Default is ``1e-6``.

    Returns
    -------
    altered_cells_df : pandas.DataFrame
        Control-volume table, including the boundary helper cells.
    conns_df_updated : pandas.DataFrame
        Connection table, including the boundary connections.
    """
    cells_df = self.make_cell_data_frame(G)
    conns_df = self.make_connection_data_frame(G)
    altered_cells_df = self.add_boundary_nodes_as_cells(G, cells_df, boundaries_df,
                                                        boundary_volume_fraction=boundary_volume_fraction)
    conns_df_updated = self.add_boundary_nodes_as_conns(G, altered_cells_df, conns_df,
                                                        boundaries_df)
    return altered_cells_df, conns_df_updated
