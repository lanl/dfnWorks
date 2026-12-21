"""Verification tests for the mapdfn ECPM upscaling.

Covers the fracture--cell area weights (mapdfn_cell_area), the anisotropic
transmissivity tensor, the per-fracture stair-step correction factor, and
cell tagging of horizontal fractures. The tests use a small stand-in for the
DFN object, so no DFNGen run is needed.

Run with ``python3 -m pytest tests/unit`` (or
``python3 tests/unit/test_mapdfn_ecpm.py``).
"""

import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pydfnworks"))

from pydfnworks.dfnGen.meshing.mapdfn_ecpm import mapdfn_cell_area as ca  # noqa: E402
from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_upscale import (  # noqa: E402
    mapdfn_porosity, mapdfn_perm_iso, mapdfn_perm_aniso)
from pydfnworks.dfnGen.meshing.mapdfn_ecpm.mapdfn_tag_cells import mapdfn_tag_cells  # noqa: E402

RNG = np.random.default_rng(20261201)
SQRT2 = math.sqrt(2.0)


class FakeDFN:
    """Minimal stand-in for the dfnWorks object used by the mapdfn functions."""

    def __init__(self, normals, centers, radii=None, aperture=None, perm=None):
        self.normal_vectors = np.asarray(normals, dtype=float)
        self.centers = np.asarray(centers, dtype=float)
        self.num_frac = len(self.normal_vectors)
        self.radii = np.asarray(radii if radii is not None else
                                [[1e6, 1e6]] * self.num_frac, dtype=float)
        self.aperture = np.asarray(aperture if aperture is not None else
                                   [1e-3] * self.num_frac, dtype=float)
        self.perm = np.asarray(perm if perm is not None else
                               [1e-10] * self.num_frac, dtype=float)

    def print_log(self, statement, level="info"):
        pass


def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def _random_normals(count):
    return [_unit(v) for v in RNG.normal(size=(count, 3))]


# --------------------------------------------------------------------------
# section_area: plane--cube section area
# --------------------------------------------------------------------------


def test_section_area_known_shapes():
    # axis-aligned plane: full face for any offset inside the cube
    assert np.allclose(ca.section_area([0, 0, 1], [0.1, 0.5, 0.9]), 1.0)
    # 45 degree plane through the center: the diagonal rectangle, area sqrt(2)
    n = _unit([1, 1, 0])
    assert np.isclose(ca.section_area(n, [0.5 * n.sum()])[0], SQRT2)
    # (1,1,1) plane through the center: regular hexagon, area 3*sqrt(3)/4
    n = _unit([1, 1, 1])
    assert np.isclose(ca.section_area(n, [0.5 * n.sum()])[0],
                      3 * math.sqrt(3) / 4)
    # (1,1,1) plane cutting off one corner at t: equilateral triangle
    t = 0.2
    side = SQRT2 * t * math.sqrt(3)
    assert np.isclose(ca.section_area(n, [t])[0], math.sqrt(3) / 4 * side**2)


def test_section_area_outside_cube_is_zero():
    for n in _random_normals(5) + [_unit([0, 0, 1]), _unit([1, 1, 0])]:
        l1 = np.abs(n).sum()
        # exact zero away from the cube; round-off level at the far corner
        assert np.all(ca.section_area(n, [-0.3, 0.0, l1 + 0.2]) == 0.0)
        assert ca.section_area(n, [l1])[0] < 1e-12


def test_section_area_sign_invariant():
    # reflecting the normal reflects the cube onto itself
    for n in _random_normals(5):
        t = np.linspace(0.05, np.abs(n).sum() - 0.05, 7)
        a = ca.section_area(n, t)
        for signs in ([-1, 1, 1], [1, -1, -1], [-1, -1, -1]):
            assert np.allclose(ca.section_area(n * signs, t), a)


def test_closed_form_matches_edge_polygon():
    for n in _random_normals(20):
        n = np.abs(n)
        if n.min() < 0.05:
            continue
        t = np.linspace(0.0, n.sum(), 41)[1:-1]
        assert np.allclose(ca._section_area_closed(n, t),
                           ca._section_area_edges(n, t), atol=1e-12)


def test_mean_section_area_is_inverse_l1():
    # Cavalieri: the integral of A(t) over the offset range is the cube
    # volume, so the mean section area is 1 / ||n||_1 (the "normal" weight).
    normals = _random_normals(10) + [_unit([1, 1, 0]), _unit([0, 0, 1]),
                                     _unit([1, 2e-4, 1])]
    for n in normals:
        l1 = np.abs(n).sum()
        t = np.linspace(0.0, l1, 20001)
        volume = np.trapezoid(ca.section_area(n, t), t)
        assert abs(volume - 1.0) < 1e-4, (n, volume)


def test_degenerate_normal_is_continuous():
    # the edge-polygon fallback and the closed form agree across the switch
    t_frac = np.array([0.2, 0.5, 0.8])
    for eps in (5e-4, 2e-3):
        n = _unit([1, eps, 1])
        a = ca.section_area(n, t_frac * n.sum())
        a0 = ca.section_area(_unit([1, 0, 1]), t_frac * _unit([1, 0, 1]).sum())
        assert np.allclose(a, a0, rtol=5e-3)


# --------------------------------------------------------------------------
# mapdfn_cell_weights
# --------------------------------------------------------------------------


def _all_cells(n):
    return {c: [0] for c in range(n**3)}


def test_normal_mode_weight():
    normals = [_unit([1, 2, 3]), _unit([0, 0, 1])]
    dfn = FakeDFN(normals, [[0, 0, 0]] * 2)
    w = ca.mapdfn_cell_weights(dfn, {0: [0, 1], 1: []}, [0, 0, 0], 2, 2,
                               1.0, "normal")
    assert np.allclose(w[0], [1 / np.abs(normals[0]).sum(), 1.0])
    assert w[1] == []


def test_unknown_mode_raises():
    dfn = FakeDFN([[0, 0, 1]], [[0, 0, 0]])
    try:
        ca.mapdfn_cell_weights(dfn, {0: [0]}, [0, 0, 0], 1, 1, 1.0, "bogus")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_section_weights_simple_planes():
    d, nc = 2.0, 4
    origin = [0.0, 0.0, 0.0]
    # horizontal plane through the middle of the k = 1 layer
    dfn = FakeDFN([[0, 0, 1]], [[3.0, 3.0, 3.0]])
    w = ca.mapdfn_cell_weights(dfn, _all_cells(nc), origin, nc, nc, d,
                               "section")
    for c, (wc, ) in w.items():
        k = c // (nc * nc)
        assert np.isclose(wc, 1.0 if k == 1 else 0.0)
    # 45 degree plane x + y = 6 through the centers of the i + j = 2 cells:
    # a diagonal cut there, and only an edge touch of the neighbors
    dfn = FakeDFN([_unit([1, 1, 0])], [[3.0, 3.0, 0.0]])
    w = ca.mapdfn_cell_weights(dfn, _all_cells(nc), origin, nc, nc, d,
                               "section")
    for c, (wc, ) in w.items():
        i, j = c % nc, (c // nc) % nc
        assert np.isclose(wc, SQRT2 if i + j == 2 else 0.0, atol=1e-12)
    # 45 degree plane x + y = 5 between diagonals: it cuts the i + j = 1 and
    # i + j = 2 cells a quarter of the way in from a corner, each sqrt(2)/2
    dfn = FakeDFN([_unit([1, 1, 0])], [[2.5, 2.5, 0.0]])
    w = ca.mapdfn_cell_weights(dfn, _all_cells(nc), origin, nc, nc, d,
                               "section")
    for c, (wc, ) in w.items():
        i, j = c % nc, (c // nc) % nc
        assert np.isclose(wc, SQRT2 / 2 if i + j in (1, 2) else 0.0,
                          atol=1e-12)


def test_section_weights_conserve_plane_area():
    # The section areas summed over a block of cells equal the area of the
    # plane inside the block, for any normal and offset.
    nc, d = 6, 1.5
    origin = [-2.0, 1.0, 0.5]
    L = nc * d
    block_center = np.array(origin) + 0.5 * L
    for n in _random_normals(8):
        point = block_center + RNG.uniform(-0.3, 0.3, 3) * L
        dfn = FakeDFN([n], [point])
        w = ca.mapdfn_cell_weights(dfn, _all_cells(nc), origin, nc, nc, d,
                                   "section")
        total = d**2 * sum(v[0] for v in w.values())
        t = 0.5 * np.abs(n).sum() + (point - block_center) @ n / L
        exact = L**2 * ca.section_area(n, [t])[0]
        assert np.isclose(total, exact, rtol=1e-10), (total, exact)


# --------------------------------------------------------------------------
# upscaling: porosity, permeability tensor, correction factor
# --------------------------------------------------------------------------


def test_weights_scale_porosity_and_iso_perm():
    b, k, d = 1e-3, 1e-10, 2.0
    ids = {0: [0], 1: [0], 2: []}
    weights = {0: [1.0], 1: [0.25], 2: []}
    phi = mapdfn_porosity(3, ids, [b], d, 0.01, weights)
    assert np.allclose(phi, [b / d, 0.25 * b / d, 0.01])
    kiso = mapdfn_perm_iso(3, ids, [k], [b], phi, d, 0.0, weights)
    assert np.allclose(kiso, [b * k / d, 0.25 * b * k / d, 0.0])
    # no weights is the flat cut
    assert np.allclose(mapdfn_porosity(3, ids, [b], d, 0.01),
                       [b / d, b / d, 0.01])


def _aniso(normals, ids, lump=False, cf=False, weights=None, d=1.0):
    nf = len(normals)
    return mapdfn_perm_aniso(nf, len(ids), ids, np.asarray(normals, float),
                             [1.0] * nf, [1.0] * nf, np.zeros(len(ids)), d,
                             0.0, lump, cf, weights)


def test_aniso_tensor_diagonal():
    # T (I - n n^T): no conductance along the normal
    k = _aniso([[0, 0, 1], [1, 0, 0], _unit([1, 1, 0])], {
        0: [0],
        1: [1],
        2: [2]
    })
    assert np.all(np.isfinite(k))  # horizontal fractures used to give NaN
    assert np.allclose(k[0], [1, 1, 0])
    assert np.allclose(k[1], [0, 1, 1])
    assert np.allclose(k[2], [0.5, 0.5, 1])


def test_aniso_tensor_lumped_off_diagonal_sign():
    # n = (1, 0, 1)/sqrt(2): T(I - nn^T) rows sum to (0, 1, 0). The old
    # rotation flipped the xz sign and returned (1, 1, 1).
    k = _aniso([_unit([1, 0, 1])], {0: [0]}, lump=True)
    assert np.allclose(k[0], [0, 1, 0], atol=1e-14)
    k = _aniso([_unit([1, 1, 1])], {0: [0]}, lump=True)
    assert np.allclose(k[0], 0.0, atol=1e-14)


def test_aniso_weights_scale_tensor():
    k1 = _aniso([_unit([1, 2, 3])], {0: [0]})
    k2 = _aniso([_unit([1, 2, 3])], {0: [0]}, weights={0: [0.4]})
    assert np.allclose(k2, 0.4 * k1)


def test_correction_factor_uses_each_cells_fracture():
    # cell 0 holds a fracture with normal along y (no stair-stepping, factor
    # 1); cell 1 holds a 45 degree fracture (factor 2 sqrt 2 along x and z).
    # The old code applied the last fracture's normal to every cell.
    normals = [[0, 1, 0], _unit([1, 0, 1])]
    ids = {0: [0], 1: [1]}
    k_off = _aniso(normals, ids)
    k_on = _aniso(normals, ids, cf=True)
    assert np.allclose(k_on[0], k_off[0])
    assert np.allclose(k_on[1], k_off[1] * [2 * SQRT2, 1, 2 * SQRT2])
    # the order of fractures in the DFN does not change cell 0
    k_rev = _aniso(normals[::-1], {0: [1], 1: [0]}, cf=True)
    assert np.allclose(k_rev, k_on)


# --------------------------------------------------------------------------
# cell tagging
# --------------------------------------------------------------------------


def test_tag_horizontal_fracture():
    nc, d = 10, 1.0
    origin = [0.0, 0.0, 0.0]
    # horizontal disc at z = 4.3 (inside layer k = 4), radius 3, centered
    # on a cell center in x and y
    dfn = FakeDFN([[0, 0, 1]], [[5.5, 5.5, 4.3]], radii=[[3.0, 3.0]])
    ids = mapdfn_tag_cells(dfn, origin, nc**3, nc, nc, nc, d)
    tagged = [c for c, f in ids.items() if f]
    assert tagged, "horizontal fracture was dropped"
    assert all(c // (nc * nc) == 4 for c in tagged)
    # tagging is by cell center inside the radius
    expected = sum(1 for i in range(nc) for j in range(nc)
                   if (i + 0.5 - 5.5)**2 + (j + 0.5 - 5.5)**2 < 9.0)
    assert len(tagged) == expected


def test_tagged_cells_have_positive_section_area():
    # every cell the tagging marks is crossed by the plane, so the section
    # weight is positive; untagged cells near the plane are not crossed
    nc, d = 8, 1.0
    origin = [0.0, 0.0, 0.0]
    for n in _random_normals(4):
        center = np.array([4.0, 4.0, 4.0]) + RNG.uniform(-0.4, 0.4, 3)
        dfn = FakeDFN([n], [center], radii=[[50.0, 50.0]])
        ids = mapdfn_tag_cells(dfn, origin, nc**3, nc, nc, nc, d)
        w = ca.mapdfn_cell_weights(dfn, _all_cells(nc), origin, nc, nc, d,
                                   "section")
        for c in range(nc**3):
            if ids[c]:
                assert w[c][0] > 0.0
            else:
                assert w[c][0] < 1e-9


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as e:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failures else 0)
