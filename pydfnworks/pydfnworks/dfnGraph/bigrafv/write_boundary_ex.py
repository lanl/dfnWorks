import numpy as np

from pydfnworks.general.logging import local_print_log


def write_ex(filename, rows):
    """
    Write one PFLOTRAN ``.ex`` boundary file.

    Parameters
    ----------
    filename : str
        Path of the ``.ex`` file. An existing file is overwritten.
    rows : list of tuple
        One ``(node_i, x, y, z, area)`` tuple per boundary face, where
        ``node_i`` is the control-volume id, ``(x, y, z)`` is the boundary
        face location, and ``area`` is the boundary face area.

    Returns
    -------
    None

    Notes
    -----
    File format::

        CONNECTIONS    <count>
        <node_i>    <x>    <y>    <z>    <area>

    Values are tab-separated. Floating-point values are written in
    scientific notation with 16 digits after the decimal point
    (``:.16e``).
    """
    with open(filename, "w") as g:
        g.write(f"CONNECTIONS\t{len(rows)}\n")
        for node_i, x, y, z, area in rows:
            g.write(f"{int(node_i)}\t{x:.16e}\t{y:.16e}\t{z:.16e}\t{area:.16e}\n")


def write_boundary_ex_files(cells_df, boundary_shift=0.01,
                            boundary_area_per_dist=1e-2):
    r"""
    Write one ``.ex`` boundary file for each of the six domain faces.

    Each boundary helper cell in ``cells_df`` is assigned one boundary face.
    The face is located beyond the helper-cell pressure point, away from
    the fracture pressure point, at a fractional offset
    ``boundary_shift``.

    Parameters
    ----------
    cells_df : pandas.DataFrame
        Control-volume table from :func:`convert_graph_to_data_frames`, with
        the fracture control volumes and the boundary helper cells. The
        following columns are used:

        - ``row_type``: ``"internal"`` for fracture control volumes.
        - ``id``: control-volume id.
        - ``x``, ``y``, ``z``: pressure point.
        - ``neg_id``: boundary face id (``-1`` to ``-6``) for helper cells,
          and ``NaN`` for fracture control volumes.
        - ``parent_cell_id``: id of the fracture control volume to which
          the helper cell belongs.
    boundary_shift : float, optional
        Outward offset :math:`\omega` as a fraction of the distance from
        the fracture pressure point; ``0.01`` places the face 1% farther
        out. Default is ``0.01``.
    boundary_area_per_dist : float, optional
        Boundary face area per unit distance :math:`R` [m]. Each face has
        area :math:`R\,d`, where :math:`d` is the distance from the
        helper-cell pressure point to its boundary face. Default is
        ``1e-2``.

    Returns
    -------
    dict
        ``{neg_id: [(node_i, x, y, z, area), ...]}``, the rows written to
        each file.

    Notes
    -----
    The following files are written to the current working directory:

    ==========================  ==========
    File                        ``neg_id``
    ==========================  ==========
    ``boundary_top.ex``         ``-1``
    ``boundary_bottom.ex``      ``-2``
    ``boundary_left_w.ex``      ``-3``
    ``boundary_front_n.ex``     ``-4``
    ``boundary_right_e.ex``     ``-5``
    ``boundary_back_s.ex``      ``-6``
    ==========================  ==========

    For a helper-cell pressure point :math:`\mathbf{p}_b` belonging to
    fracture :math:`i` with pressure point :math:`\mathbf{x}_i`, the
    boundary face is located at

    .. math::

        \mathbf{p}_{ex} = \mathbf{x}_i + (1 + \omega)(\mathbf{p}_b - \mathbf{x}_i),

    where :math:`\omega` = ``boundary_shift``. The face area is
    :math:`A_{ex} = R\,d`, with :math:`R` = ``boundary_area_per_dist`` and
    :math:`d = \lVert \mathbf{p}_{ex} - \mathbf{p}_b \rVert = \omega
    \lVert \mathbf{p}_b - \mathbf{x}_i \rVert`. Every boundary face
    therefore has the same conductance per unit permeability,
    :math:`A_{ex}/d = R`. A large fixed area at such short distances
    produces an excessively large boundary conductance, which quantizes
    the outflow and causes solute to accumulate in the helper cells.

    Helper cells whose ``parent_cell_id`` is not a fracture control volume
    are skipped. The run terminates with an error if a boundary face
    coincides with its helper-cell pressure point (:math:`d = 0`).
    """
    BOUNDARY_NAME_TO_NEG_ID = {
        "top": -1,
        "bottom": -2,
        "left_w": -3,
        "front_n": -4,
        "right_e": -5,
        "back_s": -6,
    }
    cells_df_copy = cells_df.copy()
    internal_df = cells_df_copy[cells_df_copy["row_type"] == "internal"].copy()

    boundary_df = cells_df_copy[cells_df_copy["neg_id"].notna()].copy()
    boundary_df["neg_id"] = boundary_df["neg_id"].astype(int)
    boundary_df["parent_cell_id"] = boundary_df["parent_cell_id"].astype(int)

    parent_xyz_map = internal_df.set_index("id")[["x", "y", "z"]].to_dict("index")

    # neg_id -> list of (node_i, x, y, z, area)
    boundary_rows = {neg_id: [] for neg_id in BOUNDARY_NAME_TO_NEG_ID.values()}

    for _, row in boundary_df.iterrows():
        neg_id = int(row["neg_id"])
        parent_id = int(row["parent_cell_id"])

        if neg_id not in boundary_rows:
            continue
        if parent_id not in parent_xyz_map:
            continue

        X1 = np.array([
            parent_xyz_map[parent_id]["x"],
            parent_xyz_map[parent_id]["y"],
            parent_xyz_map[parent_id]["z"],
        ], dtype=float)

        P = np.array([row["x"], row["y"], row["z"]], dtype=float)
        P_shifted = X1 + (1.0 + boundary_shift) * (P - X1)

        dist = float(np.linalg.norm(P_shifted - P))
        if dist == 0.0:
            local_print_log(
                f"Error. The boundary face of helper cell {int(row['id'])} coincides with "
                "its pressure point, so its area would be zero. Check that boundary_shift > 0 "
                "and that the boundary point does not coincide with the fracture pressure "
                "point.", 'error')

        boundary_rows[neg_id].append((
            int(row["id"]),
            float(P_shifted[0]),
            float(P_shifted[1]),
            float(P_shifted[2]),
            boundary_area_per_dist * dist,
        ))

    for name, neg_id in BOUNDARY_NAME_TO_NEG_ID.items():
        write_ex(f"boundary_{name}.ex", boundary_rows[neg_id])
    return boundary_rows


def write_boundary_ex(cells_df, boundary_shift=0.01,
                      boundary_area_per_dist=1e-2):
    r"""
    Write the six boundary ``.ex`` files.

    Calls :func:`write_boundary_ex_files`.

    Parameters
    ----------
    cells_df : pandas.DataFrame
        Control-volume table with the fracture control volumes and the
        boundary helper cells. See :func:`write_boundary_ex_files` for the
        columns used.
    boundary_shift : float, optional
        Outward offset :math:`\omega` of each boundary face. Default is
        ``0.01``.
    boundary_area_per_dist : float, optional
        Boundary face area per unit distance :math:`R` [m]. Default is
        ``1e-2``.

    Returns
    -------
    dict
        ``{neg_id: [(node_i, x, y, z, area), ...]}``, the rows written to
        each file.

    See Also
    --------
    write_boundary_ex_files : Writes the files.
    write_ex : Writes one ``.ex`` file.
    """
    return write_boundary_ex_files(cells_df, boundary_shift=boundary_shift, boundary_area_per_dist=boundary_area_per_dist)
