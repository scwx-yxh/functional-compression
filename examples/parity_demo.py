"""Example from the paper: parity function f(x1, x2) = (x1 + x2) mod 2."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running from source tree without installing the package.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from network_functional_compression import (
    build_all_characteristic_graphs,
    build_functional_codec,
    check_coloring_connectivity_condition,
    exact_error_rate,
    minimum_entropy_coloring,
    two_source_rate_bounds,
)
from network_functional_compression.probability import single_source_marginal


def parity_function(x1: int, x2: int) -> int:
    return (x1 + x2) % 2


def main() -> None:
    x1_values = [0, 1, 2, 3]
    x2_values = [0, 1]

    joint_pmf = {(x1, x2): 1.0 / 8.0 for x1 in x1_values for x2 in x2_values}
    graphs = build_all_characteristic_graphs(joint_pmf, parity_function)

    colorings = []
    for source_index, graph in enumerate(graphs):
        source_pmf = single_source_marginal(joint_pmf, source_index)
        result = minimum_entropy_coloring(graph, source_pmf, exact_max_vertices=12)
        colorings.append(result.coloring)
        print(
            f"Source {source_index + 1}: method={result.method}, "
            f"entropy={result.entropy_bits:.4f} bits, colors={result.coloring}"
        )

    ccc_report = check_coloring_connectivity_condition(
        joint_pmf,
        colorings=colorings,
        func=parity_function,
    )
    print(f"C.C.C. satisfied: {ccc_report.satisfies_ccc}")

    codec = build_functional_codec(
        joint_pmf=joint_pmf,
        colorings=colorings,
        func=parity_function,
        enforce_ccc=True,
    )
    err = exact_error_rate(joint_pmf, codec, parity_function)
    print(f"Exact decoding error on support: {err:.6f}")

    bounds = two_source_rate_bounds(joint_pmf, colorings)
    print("Theorem-33-style practical bounds:")
    print(f"R1 >= {bounds['R1_min']:.4f}")
    print(f"R2 >= {bounds['R2_min']:.4f}")
    print(f"R1 + R2 >= {bounds['R1_plus_R2_min']:.4f}")


if __name__ == "__main__":
    main()
