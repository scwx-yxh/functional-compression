"""Core tools to prototype ideas from "On Network Functional Compression".

This package focuses on practical, finite-alphabet implementations of:
1) characteristic graph construction,
2) entropy-aware graph coloring,
3) C.C.C. verification, and
4) one-stage rate-constraint calculations.
"""

from .ccc import CccReport, JointClassReport, check_coloring_connectivity_condition
from .characteristic_graph import build_all_characteristic_graphs, build_characteristic_graph
from .codec import (
    FunctionalCodec,
    build_color_partitions,
    build_functional_codec,
    build_inference_function,
    exact_error_rate,
)
from .coloring import (
    ColoringResult,
    exact_min_entropy_coloring,
    heuristic_mis_entropy_coloring,
    minimum_entropy_coloring,
)
from .graph import UndirectedGraph
from .pipeline import CompressionRun, run_functional_compression
from .finite_field import (
    PolynomialTerm,
    evaluate_on_support,
    linear_mod_q,
    polynomial_mod_q,
    product_mod_q,
    uniform_independent_joint_pmf,
)
from .rates import theorem33_rate_constraints, two_source_rate_bounds

__all__ = [
    "CccReport",
    "ColoringResult",
    "CompressionRun",
    "FunctionalCodec",
    "JointClassReport",
    "PolynomialTerm",
    "UndirectedGraph",
    "build_all_characteristic_graphs",
    "build_characteristic_graph",
    "build_color_partitions",
    "build_functional_codec",
    "build_inference_function",
    "check_coloring_connectivity_condition",
    "evaluate_on_support",
    "exact_error_rate",
    "exact_min_entropy_coloring",
    "heuristic_mis_entropy_coloring",
    "linear_mod_q",
    "minimum_entropy_coloring",
    "polynomial_mod_q",
    "product_mod_q",
    "run_functional_compression",
    "theorem33_rate_constraints",
    "two_source_rate_bounds",
    "uniform_independent_joint_pmf",
]
