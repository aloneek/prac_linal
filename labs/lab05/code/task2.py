"""PageRank for the directed graph in lab 5, task 2."""

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB.parents[1] / "template"))
from plotstyle import save, setup


LINKS = (
    (2, 4),        # Page 1
    (3, 4, 5),     # Page 2
    (4, 7),        # Page 3
    (5, 7, 8),     # Page 4
    (6, 7, 8),     # Page 5
    (7,),          # Page 6
    (8, 9, 10),    # Page 7
    (1, 2, 9, 10), # Page 8
    (1, 3, 10),    # Page 9
    (1,),          # Page 10
)


def adjacency_matrix(links):
    """Entry (i, j) counts links from source j to destination i."""
    n = len(links)
    adjacency = np.zeros((n, n), dtype=int)
    for source, targets in enumerate(links):
        for target in targets:
            adjacency[target - 1, source] += 1
    return adjacency


def spectral_pagerank(transition):
    """Return all eigenvalues and the probability vector for lambda = 1."""
    eigenvalues, eigenvectors = np.linalg.eig(transition)
    index = np.argmin(np.abs(eigenvalues - 1))
    vector = np.real_if_close(eigenvectors[:, index])
    return eigenvalues, vector / vector.sum()


def damped_pagerank(transition, damping):
    """Solve p = d M p + (1 - d) u for uniform teleportation."""
    n = len(transition)
    uniform = np.full(n, 1 / n)
    return np.linalg.solve(np.eye(n) - damping * transition, (1 - damping) * uniform)


def draw_graph(links, figures):
    n = len(links)
    angles = np.pi / 2 - 2 * np.pi * np.arange(n) / n
    positions = np.column_stack((np.cos(angles), np.sin(angles)))

    fig, ax = plt.subplots(figsize=(6, 5.4))
    for source, targets in enumerate(links):
        for target in targets:
            is_cycle = target - 1 == (source + 1) % n
            arrow = FancyArrowPatch(
                positions[source], positions[target - 1],
                arrowstyle="-|>", mutation_scale=13,
                shrinkA=14, shrinkB=14,
                linewidth=1.6 if is_cycle else 1.1,
                color="#204d73" if is_cycle else "#657587",
                zorder=2 if is_cycle else 1,
            )
            ax.add_patch(arrow)
    ax.scatter(*positions.T, s=440, color="#eaf1fa",
               edgecolors="#204d73", linewidths=1.3, zorder=3)
    for page, (x, y) in enumerate(positions, start=1):
        ax.text(x, y, str(page), ha="center", va="center",
                color="#152e48", weight="bold", zorder=4)
    ax.set(xlim=(-1.12, 1.12), ylim=(-1.17, 1.17), aspect="equal")
    ax.set_axis_off()
    save(fig, "t2_graph", figures_dir=figures)
    fig.savefig(figures / "t2_graph.png")
    plt.close(fig)


def main():
    adjacency = adjacency_matrix(LINKS)
    out_degree = adjacency.sum(axis=0)
    transition = adjacency / out_degree
    eigenvalues, scores = spectral_pagerank(transition)
    damped_scores = damped_pagerank(transition, 0.85)
    order = np.argsort(-scores)
    residual = float(np.linalg.norm(transition @ scores - scores, ord=np.inf))

    figures = LAB / "figures"
    setup()
    draw_graph(LINKS, figures)
    results = {
        "links": LINKS,
        "in_degree": adjacency.sum(axis=1).tolist(),
        "out_degree": out_degree.tolist(),
        "transition": transition.tolist(),
        "eigenvalues": [[float(value.real), float(value.imag)] for value in eigenvalues],
        "scores_d1": scores.tolist(),
        "scores_d085": damped_scores.tolist(),
        "order_d1": (order + 1).tolist(),
        "order_d085": (np.argsort(-damped_scores) + 1).tolist(),
        "residual_inf_d1": residual,
    }
    (figures / "t2_results.json").write_text(json.dumps(results, indent=2) + "\n")
    formatted = [f"{page + 1}: {scores[page]:.6f}" for page in order]
    print("PageRank (d = 1):", ", ".join(formatted))
    print(f"Stationary residual (infinity norm): {residual:.3g}")


if __name__ == "__main__":
    main()
