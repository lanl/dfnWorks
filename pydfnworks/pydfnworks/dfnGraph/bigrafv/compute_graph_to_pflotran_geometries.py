import numpy as np
import pandas as pd

from pydfnworks.general.logging import local_print_log


def compute_graph_to_pflotran_geometries(cells_df,
                                         conns_df,
                                         face_eps=0.05,
                                         geometry_tol=1e-6):
    """
    Compute the PFLOTRAN face point and face area for each connection.

    For each connection ``i``-``j``, the graph node ``gn`` at
    ``(xc, yc, zc)`` is projected onto the segment ``[Xi, Xj]`` between the
    two cell centers. The face point ``p`` is placed as follows:

    1. **Normal case**: ``p`` is the orthogonal projection of ``gn`` onto
       ``[Xi, Xj]``.
    2. **Colinear endpoint case**: if ``gn`` sits on ``Xi`` or ``Xj``
       (within tolerance) and is colinear with the segment, ``p`` is the
       midpoint of ``[Xi, Xj]``.
    3. **Near-endpoint case**: if the projection parameter ``t`` is within
       ``face_eps`` of either end (``t <= face_eps`` or ``t >= 1 - face_eps``),
       ``p`` is moved inward to ``t = face_eps`` or ``t = 1 - face_eps``. A face
       point on a cell center makes PFLOTRAN fail with
       ``"Face ... cannot be projected ..."``.

    The face area is scaled by the ratio of the straight-line distance
    between the cell centers to the path length through the graph node,
    ``ahat = area * |Xi - Xj| / (|Xi - gn| + |gn - Xj|)``.

    Parameters
    ----------
    cells_df : pandas.DataFrame
        Cell table with columns ``id``, ``x``, ``y`` and ``z``.
    conns_df : pandas.DataFrame
        Connection table with columns ``i``, ``j``, ``xc``, ``yc``, ``zc``
        and ``area``.
    face_eps : float, optional
        How close, as a fraction of the segment, the face point may get to
        either cell center. Default is ``0.05``.
    geometry_tol : float, optional
        Relative tolerance for the colinear endpoint case. ``gn`` counts as
        on an endpoint if its distance to it is less than
        ``geometry_tol * max(L, 1.0)``, where ``L = |Xi - Xj|``. Also the
        smallest allowed distance between two connected cell centers, in
        meters. Default is ``1e-6``.

    Returns
    -------
    pandas.DataFrame
        One row per connection with columns ``i``, ``j``, ``xp``, ``yp``,
        ``zp`` and ``ahat``.

    Notes
    -----
    Logs an error and exits if the two cell centers of a connection are
    closer than ``geometry_tol`` (in meters), naming the two cells. Coincident
    centers would put the face point on a cell center and give a zero
    connection length and ``ahat = 0``. Because ``lij >= l3``, this check
    also rules out ``lij = 0`` in the ``ahat`` formula.

    Quantities computed for each connection:

    .. list-table::
       :header-rows: 1
       :widths: 15 85

       * - Symbol
         - Description
       * - ``Xi``, ``Xj``
         - Centers of cells ``i`` and ``j``, from ``cells_df``.
       * - ``gn``
         - Graph node ``(xc, yc, zc)``, from ``conns_df``.
       * - ``l1``
         - ``|Xi - gn|``
       * - ``l2``
         - ``|gn - Xj|``
       * - ``l3``
         - ``|Xi - Xj|``, the PFLOTRAN connection length.
       * - ``lij``
         - ``l1 + l2``
       * - ``ahat``
         - Scaled face area, ``area * l3 / lij``.
       * - ``xp, yp, zp``
         - The PFLOTRAN face point ``p``.
    """
    cent = {
        int(r.id): np.array([r.x, r.y, r.z], float)
        for _, r in cells_df.iterrows()
    }
    if "row_type" in cells_df.columns:
        boundary_ids = set(cells_df.loc[cells_df["row_type"] == "boundary", "id"].astype(int))
    else:
        boundary_ids = set()

    xp, yp, zp = [], [], []
    ahats = []
    for _, r in conns_df.iterrows():
        Xi = cent[int(r.i)]
        Xj = cent[int(r.j)]
        gn = np.array([r.xc, r.yc, r.zc], float)

        v = Xj - Xi
        L = np.linalg.norm(v)
        denom = float(v @ v)

        if L < geometry_tol:
            i, j = int(r.i), int(r.j)
            if j in boundary_ids:
                cells = f"fracture {i} and its boundary cell {j}"
            elif i in boundary_ids:
                cells = f"fracture {j} and its boundary cell {i}"
            else:
                cells = f"fractures {i} and {j}"
            local_print_log(
                f"Error. The cell centers of {cells} are {L:.3g} m apart, at "
                f"({Xi[0]:.6g}, {Xi[1]:.6g}, {Xi[2]:.6g}). Connected cells need distinct "
                f"centers (at least {geometry_tol:g} m apart), otherwise the connection has "
                "zero length and zero face area.", 'error')

        # path lengths through the original graph node
        l1 = np.linalg.norm(gn - Xi)
        l2 = np.linalg.norm(Xj - gn)
        l3 = L
        lij = l1 + l2

        t = ((gn - Xi) @ v) / denom
        # orthogonal distance from gn to the line through Xi and Xj
        offset_orth = np.linalg.norm(gn - (Xi + t * v))

        # Case 2: gn is on an endpoint and colinear with the segment
        is_endpoint = min(l1, l2) < geometry_tol * max(L, 1.0)
        is_colinear = offset_orth < geometry_tol * max(L, 1.0)

        if is_endpoint and is_colinear:
            p_proj = 0.5 * (Xi + Xj)
        elif t <= face_eps:
            # Case 3: keep the face away from the endpoints
            p_proj = Xi + face_eps * v
        elif t >= 1.0 - face_eps:
            p_proj = Xi + (1.0 - face_eps) * v
        else:
            # Case 1
            p_proj = Xi + t * v

        ahat = float(r.area) * (l3 / lij)

        xp.append(p_proj[0])
        yp.append(p_proj[1])
        zp.append(p_proj[2])
        ahats.append(ahat)

    return pd.DataFrame({
        "i": conns_df["i"].values,
        "j": conns_df["j"].values,
        "xp": xp,
        "yp": yp,
        "zp": zp,
        "ahat": ahats
    })
