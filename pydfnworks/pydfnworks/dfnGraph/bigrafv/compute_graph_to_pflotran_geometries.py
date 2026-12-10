import numpy as np
import pandas as pd

from pydfnworks.general.logging import local_print_log


def compute_graph_to_pflotran_geometries(cells_df,
                                         conns_df,
                                         face_eps=0.05,
                                         geometry_tol=1e-6):
    r"""
    Compute the TPFA-compatible face location and connection area of each
    connection.

    The physical intersection :math:`\mathbf{g}_{ij}` is not, in general,
    located on the line joining the two pressure points, so the geometry
    inherited directly from the bipartite graph is not K-orthogonal. Two
    operations are therefore applied to each connection :math:`\sigma_{ij}`.

    *Projection of the intersection.* The intersection is orthogonally
    projected onto the line containing :math:`\mathbf{x}_i` and
    :math:`\mathbf{x}_j`,

    .. math::

        s_0 = \frac{(\mathbf{g}_{ij} - \mathbf{x}_i)\cdot
                    (\mathbf{x}_j - \mathbf{x}_i)}
                   {(\mathbf{x}_j - \mathbf{x}_i)\cdot
                    (\mathbf{x}_j - \mathbf{x}_i)}.

    If :math:`\mathbf{g}_{ij}` is approximately collinear with the
    pressure-point connection and coincident with either pressure point
    within ``geometry_tol``, the intersection does not define a usable face
    location, and the computational face is placed at the midpoint
    :math:`\tfrac{1}{2}(\mathbf{x}_i + \mathbf{x}_j)`. Otherwise, the
    projection parameter is restricted to
    :math:`s \in [\varepsilon_t, 1 - \varepsilon_t]`, with
    :math:`\varepsilon_t` = ``face_eps``, and the face location is
    :math:`\mathbf{p}_{proj} = \mathbf{x}_i + s(\mathbf{x}_j - \mathbf{x}_i)`.
    A computational face located on a pressure point cannot be projected by
    PFLOTRAN.

    *Effective connection area.* The original graph connection
    :math:`\mathbf{x}_i \to \mathbf{g}_{ij} \to \mathbf{x}_j` has length
    :math:`\ell_i + \ell_j`, whereas the TPFA connection has length
    :math:`\ell^\star_{ij} = \lVert \mathbf{x}_j - \mathbf{x}_i \rVert
    \le \ell_i + \ell_j`. To preserve the effective conductance, the area is
    scaled by the geometric factor
    :math:`\gamma_{ij} = \ell^\star_{ij} / (\ell_i + \ell_j)`,

    .. math::

        \hat{A}_{ij} = \gamma_{ij} A_{ij}.

    Parameters
    ----------
    cells_df : pandas.DataFrame
        Control-volume table with columns ``id``, ``x``, ``y``, and ``z``.
    conns_df : pandas.DataFrame
        Connection table with columns ``i``, ``j``, ``xc``, ``yc``, ``zc``,
        and ``area``.
    face_eps : float, optional
        Minimum fractional distance :math:`\varepsilon_t` of the
        computational face from either pressure point. Default is ``0.05``.
    geometry_tol : float, optional
        Geometric tolerance [m]. An intersection is treated as coincident
        with a pressure point if their distance is less than
        ``geometry_tol * max(L, 1.0)``, where
        :math:`L = \ell^\star_{ij}`. It is also the minimum distance between
        two connected pressure points. Default is ``1e-6``.

    Returns
    -------
    pandas.DataFrame
        One row per connection with columns ``i``, ``j``, ``xp``, ``yp``,
        ``zp``, and ``ahat``, where ``(xp, yp, zp)`` is
        :math:`\mathbf{p}_{proj}` and ``ahat`` is :math:`\hat{A}_{ij}`.

    Notes
    -----
    The run terminates with an error, naming the two control volumes, if
    the pressure points of a connection are closer than ``geometry_tol``.
    Coincident pressure points would place the computational face on a
    pressure point and give a zero connection length and
    :math:`\hat{A}_{ij} = 0`. Because :math:`\ell_i + \ell_j \ge
    \ell^\star_{ij}`, this check also excludes a zero denominator in
    :math:`\gamma_{ij}`.

    Quantities computed for each connection:

    .. list-table::
       :header-rows: 1
       :widths: 20 80

       * - Variable
         - Description
       * - ``Xi``, ``Xj``
         - Pressure points :math:`\mathbf{x}_i` and :math:`\mathbf{x}_j`,
           from ``cells_df``.
       * - ``gn``
         - Physical intersection :math:`\mathbf{g}_{ij}` = ``(xc, yc, zc)``,
           from ``conns_df``.
       * - ``l1``, ``l2``
         - :math:`\ell_i = \lVert \mathbf{x}_i - \mathbf{g}_{ij} \rVert` and
           :math:`\ell_j = \lVert \mathbf{g}_{ij} - \mathbf{x}_j \rVert`.
       * - ``l3``
         - :math:`\ell^\star_{ij}`, the TPFA connection length.
       * - ``lij``
         - :math:`\ell_i + \ell_j`.
       * - ``ahat``
         - :math:`\hat{A}_{ij} = A_{ij}\,\ell^\star_{ij} / (\ell_i + \ell_j)`.
       * - ``xp, yp, zp``
         - Computational face location :math:`\mathbf{p}_{proj}`.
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
                f"Error. The pressure points of {cells} are {L:.3g} m apart, at "
                f"({Xi[0]:.6g}, {Xi[1]:.6g}, {Xi[2]:.6g}). Connected control volumes require "
                f"distinct pressure points (at least {geometry_tol:g} m apart); otherwise the "
                "connection has zero length and zero area.", 'error')

        # lengths of the original graph connection through the intersection
        l1 = np.linalg.norm(gn - Xi)
        l2 = np.linalg.norm(Xj - gn)
        l3 = L
        lij = l1 + l2

        t = ((gn - Xi) @ v) / denom
        # orthogonal distance from the intersection to the pressure-point line
        offset_orth = np.linalg.norm(gn - (Xi + t * v))

        # intersection coincides with a pressure point and is collinear: midpoint
        is_endpoint = min(l1, l2) < geometry_tol * max(L, 1.0)
        is_collinear = offset_orth < geometry_tol * max(L, 1.0)

        if is_endpoint and is_collinear:
            p_proj = 0.5 * (Xi + Xj)
        elif t <= face_eps:
            # keep the computational face at least face_eps from either pressure point
            p_proj = Xi + face_eps * v
        elif t >= 1.0 - face_eps:
            p_proj = Xi + (1.0 - face_eps) * v
        else:
            # orthogonal projection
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
