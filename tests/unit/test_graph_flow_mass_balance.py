"""Graph flow must conserve mass for every edge conductance model.

Run with ``python3 -m pytest tests/unit`` (or
``python3 tests/unit/test_graph_flow_mass_balance.py``).
"""

import itertools
import math
import sys
from pathlib import Path

import networkx as nx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pydfnworks"))

from pydfnworks.dfnGraph.attributes.conductance import add_weight  # noqa: E402
from pydfnworks.dfnGraph.flow.graph_flow import solve_flow_on_graph  # noqa: E402

PERM = 2e-12
APERTURE = 5e-6
VISCOSITY = 8.9e-4
INLET, OUTLET = 0, 5


def _solve(model, **kwargs):
    """Solve flow on three fractures in series (cliques of 3, 4, and 3 nodes)."""
    G = nx.Graph()
    lengths = [4.0, 7.0, 2.0, 5.0, 3.0, 6.0]
    fracs = [(1, 's'), (1, 2), (1, 2), (2, 3), (2, 3), (3, 't')]
    for n, (length, frac) in enumerate(zip(lengths, fracs)):
        G.add_node(n, length=length, frac=frac,
                   inletflag=(n == INLET), outletflag=(n == OUTLET))
    for f, nodes in {1: [0, 1, 2], 2: [1, 2, 3, 4], 3: [3, 4, 5]}.items():
        for u, v in itertools.combinations(nodes, 2):
            if G.has_edge(u, v):
                continue
            G.add_edge(u, v, frac=f, perm=PERM, iperm=1 / PERM, b=APERTURE,
                       length=3.0 + 1.7 * (v - u) + 0.3 * u, diameter=20.0,
                       area=APERTURE * 0.5 * (lengths[u] + lengths[v]))
    add_weight(G, model=model, **kwargs)
    return solve_flow_on_graph(G, 2e6, 1e6, VISCOSITY, 1.0)


def _assert_mass_balance(H):
    q_in = H.out_degree(INLET, weight='vol_flow_rate')
    q_out = H.in_degree(OUTLET, weight='vol_flow_rate')
    assert q_in > 0
    assert math.isclose(q_in, q_out, rel_tol=1e-9)
    for n in range(1, 5):
        assert math.isclose(H.in_degree(n, weight='vol_flow_rate'),
                            H.out_degree(n, weight='vol_flow_rate'),
                            rel_tol=1e-9)


def test_karra_mass_balance():
    _assert_mass_balance(_solve("karra"))


def test_doolaeghe_divide_mass_balance():
    _assert_mass_balance(_solve("doolaeghe", mp_correction="divide"))


def test_doolaeghe_uncorrected_mass_balance():
    _assert_mass_balance(_solve("doolaeghe", mp_correction="none"))


def test_karra_flow_rate_is_flux_times_area():
    for _, _, d in _solve("karra").edges(data=True):
        assert math.isclose(d['vol_flow_rate'], d['flux'] * d['area'],
                            rel_tol=1e-12)


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError:
                failed += 1
                print(f"FAIL {name}")
    sys.exit(1 if failed else 0)
