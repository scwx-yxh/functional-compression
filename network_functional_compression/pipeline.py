"""End-to-end functional compression pipeline helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Hashable, Mapping, Tuple

from .ccc import CccReport, check_coloring_connectivity_condition
from .characteristic_graph import build_all_characteristic_graphs
from .codec import FunctionalCodec, build_functional_codec, exact_error_rate
from .coloring import ColoringResult, minimum_entropy_coloring
from .graph import UndirectedGraph
from .probability import single_source_marginal
from .rates import theorem33_rate_constraints


@dataclass(frozen=True)
class CompressionRun:
    """Artifacts produced by one end-to-end compression run."""

    source_graphs: Tuple[UndirectedGraph, ...]
    coloring_results: Tuple[ColoringResult, ...]
    colorings: Tuple[Dict[Hashable, int], ...]
    ccc_report: CccReport
    codec: FunctionalCodec | None
    error_rate: float | None
    rate_constraints: Dict[Tuple[int, ...], float]


def run_functional_compression(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    func: Callable[..., Hashable],
    exact_max_vertices: int = 12,
    random_restarts: int = 16,
    seed: int = 0,
) -> CompressionRun:
    """Run graph construction, coloring, C.C.C., decode table, and rate bounds."""
    graphs = build_all_characteristic_graphs(joint_pmf, func)

    coloring_results = []
    colorings = []
    for idx, graph in enumerate(graphs):
        marginal = single_source_marginal(joint_pmf, idx)
        result = minimum_entropy_coloring(
            graph=graph,
            vertex_pmf=marginal,
            exact_max_vertices=exact_max_vertices,
            random_restarts=random_restarts,
            seed=seed + idx,
        )
        coloring_results.append(result)
        colorings.append(dict(result.coloring))

    colorings_tuple = tuple(colorings)
    ccc_report = check_coloring_connectivity_condition(
        joint_pmf=joint_pmf,
        colorings=colorings_tuple,
        func=func,
    )

    codec = None
    error = None
    if ccc_report.satisfies_ccc:
        codec = build_functional_codec(
            joint_pmf=joint_pmf,
            colorings=colorings_tuple,
            func=func,
            enforce_ccc=False,
        )
        error = exact_error_rate(joint_pmf, codec, func)

    constraints = theorem33_rate_constraints(joint_pmf, colorings_tuple)
    return CompressionRun(
        source_graphs=graphs,
        coloring_results=tuple(coloring_results),
        colorings=colorings_tuple,
        ccc_report=ccc_report,
        codec=codec,
        error_rate=error,
        rate_constraints=constraints,
    )

