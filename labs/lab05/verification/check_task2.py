"""Verify the stored PageRank results with exact rational arithmetic."""

import json
from pathlib import Path

import numpy as np
import sympy as sp


results = json.loads(
    (Path(__file__).resolve().parents[1] / "figures" / "t2_results.json").read_text()
)
links = results["links"]
n = len(links)
arcs = [(source, target - 1) for source, targets in enumerate(links) for target in targets]
assert 10 <= n <= 15 and 25 <= len(arcs) <= 50
assert all(links) and all(0 <= target < n for _, target in arcs)

cycle = {(source, (source + 1) % n) for source in range(n)}
assert cycle <= set(arcs) and (1, 3) in arcs

transition = sp.Matrix(
    n, n, lambda i, j: sp.Rational(arcs.count((j, i)), len(links[j]))
)
assert sp.ones(1, n) * transition == sp.ones(1, n)
np.testing.assert_allclose(results["transition"], np.array(transition).astype(float))

(vector,) = (transition - sp.eye(n)).nullspace()
stationary = vector / sum(vector)
assert all(value > 0 for value in stationary)
expected = sp.Matrix([2868, 1992, 1126, 2661, 1551, 517, 2484, 2232, 1386, 1848]) / 18665
assert stationary == expected and transition * stationary == stationary
assert results["order_d1"] == [1, 4, 7, 8, 2, 10, 5, 9, 3, 6]
np.testing.assert_allclose(results["scores_d1"], list(map(float, stationary)), atol=1e-14)

roots = [complex(*parts) for parts in results["eigenvalues"]]
polynomial = transition.charpoly()
np.testing.assert_allclose(np.poly(roots), [float(c) for c in polynomial.all_coeffs()], atol=1e-12)
np.testing.assert_allclose(
    np.linalg.matrix_power(np.array(transition).astype(float), 120),
    np.broadcast_to(np.array(stationary).astype(float), (n, n)),
    atol=1e-12,
    rtol=0,
)

damping = sp.Rational(17, 20)
damped = (sp.eye(n) - damping * transition).inv() * ((1 - damping) * sp.ones(n, 1) / n)
np.testing.assert_allclose(results["scores_d085"], list(map(float, damped)), atol=1e-14)
assert results["order_d085"] == [1, 7, 4, 8, 2, 10, 5, 9, 3, 6]
print("OK: graph, transition matrix, all eigenvalues, both rankings and convergence.")
