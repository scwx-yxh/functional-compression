"""Characteristic graph construction from a joint PMF and target function."""

from __future__ import annotations

from itertools import combinations
from typing import Callable, Hashable, Mapping, Sequence, Tuple

from .graph import UndirectedGraph
from .probability import _eval_function, infer_alphabets, normalize_pmf


def build_characteristic_graph(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    source_index: int,
    func: Callable[..., Hashable],
    alphabets: Sequence[Sequence[Hashable]] | None = None,
) -> UndirectedGraph:
    """Build G_Xi for one source, following Definition 5/6 in the paper.

    Vertices are source symbols. Two source symbols are connected if there exists
    at least one context of the other variables with non-zero joint probability
    for both symbols and different function values.
    """
    normalized = normalize_pmf(joint_pmf)
    sample = next(iter(normalized))
    num_sources = len(sample)
    if source_index < 0 or source_index >= num_sources:
        raise ValueError(f"Invalid source_index {source_index} for {num_sources} sources.")

    if alphabets is None:
        alphabets = infer_alphabets(normalized, num_sources)
    if len(alphabets) != num_sources:
        raise ValueError("alphabets must have one entry per source.")

    source_alphabet = tuple(alphabets[source_index])
    graph = UndirectedGraph(source_alphabet)

    # context -> {source_symbol -> function_value}
    context_outputs: dict[Tuple[Hashable, ...], dict[Hashable, Hashable]] = {}
    for point, p in normalized.items():
        if p <= 0.0:
            continue
        value = point[source_index]
        context = point[:source_index] + point[source_index + 1 :]
        func_value = _eval_function(func, point)
        by_source = context_outputs.setdefault(context, {})
        by_source[value] = func_value

    for by_source in context_outputs.values():
        for (value_a, out_a), (value_b, out_b) in combinations(by_source.items(), 2):
            if out_a != out_b:
                graph.add_edge(value_a, value_b)

    return graph


def build_all_characteristic_graphs(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    func: Callable[..., Hashable],
    alphabets: Sequence[Sequence[Hashable]] | None = None,
) -> Tuple[UndirectedGraph, ...]:
    """Build characteristic graphs for all source coordinates."""
    normalized = normalize_pmf(joint_pmf)
    num_sources = len(next(iter(normalized)))
    if alphabets is None:
        alphabets = infer_alphabets(normalized, num_sources)
    return tuple(
        build_characteristic_graph(
            normalized,
            source_index=i,
            func=func,
            alphabets=alphabets,
        )
        for i in range(num_sources)
    )

