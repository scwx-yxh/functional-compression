"""Blocklength-n helpers for graph powers and IID source extensions."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import prod
from typing import Callable, Dict, Hashable, Mapping, Sequence, Tuple

from .coloring import ColoringResult, minimum_entropy_coloring
from .graph import UndirectedGraph
from .probability import _eval_function, infer_alphabets, normalize_pmf


def graph_power(graph: UndirectedGraph, blocklength: int) -> UndirectedGraph:
    """Return the OR power graph G^n used for characteristic graph coding.

    Vertices are length-n sequences over ``graph.vertices``.  Two sequences are
    adjacent when at least one coordinate pair is adjacent in the base graph.
    """
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")
    if not graph.vertices:
        return UndirectedGraph(())

    vertices = tuple(product(graph.vertices, repeat=blocklength))
    powered = UndirectedGraph(vertices)
    for left, right in combinations(vertices, 2):
        if any(graph.has_edge(a, b) for a, b in zip(left, right)):
            powered.add_edge(left, right)
    return powered


def iid_sequence_pmf(
    symbol_pmf: Mapping[Hashable, float],
    blocklength: int,
) -> Dict[Tuple[Hashable, ...], float]:
    """IID product PMF over length-n sequences from a single-symbol PMF."""
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")
    filtered = {symbol: float(p) for symbol, p in symbol_pmf.items() if p > 0.0}
    total = sum(filtered.values())
    if total <= 0.0:
        raise ValueError("symbol_pmf has non-positive total probability.")
    normalized = {symbol: p / total for symbol, p in filtered.items()}

    out: Dict[Tuple[Hashable, ...], float] = {}
    for sequence in product(normalized.keys(), repeat=blocklength):
        probability = 1.0
        for symbol in sequence:
            probability *= normalized[symbol]
        out[tuple(sequence)] = probability
    return out


def source_sequence_alphabets(
    alphabets: Sequence[Sequence[Hashable]],
    blocklength: int,
) -> Tuple[Tuple[Tuple[Hashable, ...], ...], ...]:
    """All length-n source sequences for each source alphabet."""
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")
    out = []
    for alphabet in alphabets:
        alphabet_tuple = tuple(alphabet)
        out.append(tuple(tuple(seq) for seq in product(alphabet_tuple, repeat=blocklength)))
    return tuple(out)


def iid_block_joint_pmf(
    single_letter_joint_pmf: Mapping[Tuple[Hashable, ...], float],
    blocklength: int,
    alphabets: Sequence[Sequence[Hashable]] | None = None,
    max_joint_sequences: int = 1_000_000,
) -> Dict[Tuple[Tuple[Hashable, ...], ...], float]:
    """IID block extension of a single-letter joint PMF.

    Output keys are source-wise blocks:
    ``((x_1[1],...,x_1[n]), ..., (x_M[1],...,x_M[n]))``.
    """
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")

    normalized = normalize_pmf(single_letter_joint_pmf)
    num_sources = len(next(iter(normalized)))
    if alphabets is None:
        alphabets = infer_alphabets(normalized, num_sources)
    if len(alphabets) != num_sources:
        raise ValueError("alphabets must have one entry per source.")

    sequence_alphabets = source_sequence_alphabets(alphabets, blocklength)
    total_candidates = prod(len(values) for values in sequence_alphabets)
    if total_candidates > max_joint_sequences:
        raise ValueError(
            "Block joint PMF would require "
            f"{total_candidates} candidates; increase max_joint_sequences if intended."
        )

    out: Dict[Tuple[Tuple[Hashable, ...], ...], float] = {}
    for source_blocks in product(*sequence_alphabets):
        probability = 1.0
        for t in range(blocklength):
            point = tuple(source_blocks[source_index][t] for source_index in range(num_sources))
            probability *= normalized.get(point, 0.0)
            if probability == 0.0:
                break
        if probability > 0.0:
            out[tuple(source_blocks)] = probability
    return out


def make_block_function(func: Callable[..., Hashable]) -> Callable[..., Tuple[Hashable, ...]]:
    """Lift a single-letter function to source-wise length-n blocks."""

    def block_func(*source_blocks: Tuple[Hashable, ...]) -> Tuple[Hashable, ...]:
        if not source_blocks:
            raise ValueError("At least one source block is required.")
        blocklength = len(source_blocks[0])
        if any(len(block) != blocklength for block in source_blocks):
            raise ValueError("All source blocks must have the same blocklength.")
        return tuple(
            _eval_function(func, tuple(block[t] for block in source_blocks))
            for t in range(blocklength)
        )

    return block_func


@dataclass(frozen=True)
class GraphPowerColoringResult:
    """Coloring result for an n-th graph power."""

    graph: UndirectedGraph
    coloring_result: ColoringResult
    blocklength: int

    @property
    def entropy_rate_bits(self) -> float:
        return self.coloring_result.entropy_bits / self.blocklength


def color_graph_power(
    graph: UndirectedGraph,
    vertex_pmf: Mapping[Hashable, float],
    blocklength: int,
    exact_max_vertices: int = 12,
    random_restarts: int = 16,
    seed: int = 0,
) -> GraphPowerColoringResult:
    """Build and color ``graph_power(graph, blocklength)``."""
    powered = graph_power(graph, blocklength)
    sequence_pmf = iid_sequence_pmf(vertex_pmf, blocklength)
    result = minimum_entropy_coloring(
        graph=powered,
        vertex_pmf=sequence_pmf,
        exact_max_vertices=exact_max_vertices,
        random_restarts=random_restarts,
        seed=seed,
    )
    return GraphPowerColoringResult(
        graph=powered,
        coloring_result=result,
        blocklength=blocklength,
    )
