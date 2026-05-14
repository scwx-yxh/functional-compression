"""Entropy-aware coloring algorithms for characteristic graphs."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, Hashable, Mapping, Sequence, Set

from .graph import UndirectedGraph


@dataclass(frozen=True)
class ColoringResult:
    """Coloring output with entropy and method metadata."""

    coloring: Dict[Hashable, int]
    entropy_bits: float
    method: str


def _normalize_vertex_pmf(
    graph: UndirectedGraph,
    vertex_pmf: Mapping[Hashable, float],
) -> Dict[Hashable, float]:
    out: Dict[Hashable, float] = {}
    for vertex in graph.vertices:
        out[vertex] = max(0.0, float(vertex_pmf.get(vertex, 0.0)))
    total = sum(out.values())
    if total <= 0.0:
        uniform = 1.0 / len(graph.vertices)
        return {vertex: uniform for vertex in graph.vertices}
    return {vertex: p / total for vertex, p in out.items()}


def _entropy_from_masses(masses: Sequence[float]) -> float:
    total = sum(masses)
    if total <= 0.0:
        return 0.0
    entropy = 0.0
    for mass in masses:
        if mass <= 0.0:
            continue
        p = mass / total
        entropy -= p * math.log2(p)
    return entropy


def is_valid_coloring(
    graph: UndirectedGraph,
    coloring: Mapping[Hashable, int],
) -> bool:
    """Check that adjacent vertices have different colors."""
    if set(coloring.keys()) != set(graph.vertices):
        return False
    for u, v in graph.edges():
        if coloring[u] == coloring[v]:
            return False
    return True


def color_entropy(
    coloring: Mapping[Hashable, int],
    vertex_pmf: Mapping[Hashable, float],
) -> float:
    """Entropy of the induced color random variable."""
    masses: Dict[int, float] = {}
    for vertex, color in coloring.items():
        p = max(0.0, float(vertex_pmf.get(vertex, 0.0)))
        masses[color] = masses.get(color, 0.0) + p
    return _entropy_from_masses(list(masses.values()))


def _optimistic_entropy_lower_bound(
    color_masses: Sequence[float],
    remaining_mass: float,
) -> float:
    """Lower bound: best case puts all remaining mass into the largest class."""
    if remaining_mass <= 0.0:
        return _entropy_from_masses(color_masses)
    if not color_masses:
        return 0.0
    masses = list(color_masses)
    largest_idx = max(range(len(masses)), key=lambda i: masses[i])
    masses[largest_idx] += remaining_mass
    return _entropy_from_masses(masses)


def exact_min_entropy_coloring(
    graph: UndirectedGraph,
    vertex_pmf: Mapping[Hashable, float],
    max_vertices: int = 12,
) -> ColoringResult:
    """Exact minimum-entropy coloring via branch-and-bound.

    This scales exponentially and is intended for small characteristic graphs.
    """
    if len(graph.vertices) == 0:
        return ColoringResult(coloring={}, entropy_bits=0.0, method="exact")
    if len(graph.vertices) > max_vertices:
        raise ValueError(
            f"Exact coloring disabled for {len(graph.vertices)} vertices; "
            f"increase max_vertices or use heuristic_mis_entropy_coloring()."
        )

    weights = _normalize_vertex_pmf(graph, vertex_pmf)
    ordering = sorted(
        graph.vertices,
        key=lambda v: (graph.degree(v), weights[v]),
        reverse=True,
    )
    suffix_mass = [0.0] * (len(ordering) + 1)
    for idx in range(len(ordering) - 1, -1, -1):
        suffix_mass[idx] = suffix_mass[idx + 1] + weights[ordering[idx]]

    best_entropy = float("inf")
    best_coloring: Dict[Hashable, int] = {}

    partial_coloring: Dict[Hashable, int] = {}
    color_classes: list[Set[Hashable]] = []
    color_masses: list[float] = []

    def backtrack(position: int) -> None:
        nonlocal best_entropy, best_coloring

        if position == len(ordering):
            value = _entropy_from_masses(color_masses)
            if value + 1e-15 < best_entropy:
                best_entropy = value
                best_coloring = dict(partial_coloring)
            return

        lower_bound = _optimistic_entropy_lower_bound(color_masses, suffix_mass[position])
        if lower_bound + 1e-15 >= best_entropy:
            return

        vertex = ordering[position]
        mass = weights[vertex]

        class_indices = sorted(
            range(len(color_classes)),
            key=lambda idx: color_masses[idx],
            reverse=True,
        )
        neighbors = graph.adjacency[vertex]

        for class_idx in class_indices:
            if any((neighbor in color_classes[class_idx]) for neighbor in neighbors):
                continue
            partial_coloring[vertex] = class_idx
            color_classes[class_idx].add(vertex)
            color_masses[class_idx] += mass

            backtrack(position + 1)

            color_masses[class_idx] -= mass
            color_classes[class_idx].remove(vertex)
            del partial_coloring[vertex]

        partial_coloring[vertex] = len(color_classes)
        color_classes.append({vertex})
        color_masses.append(mass)

        backtrack(position + 1)

        color_masses.pop()
        color_classes.pop()
        del partial_coloring[vertex]

    backtrack(0)
    return ColoringResult(coloring=best_coloring, entropy_bits=best_entropy, method="exact")


def _greedy_weighted_independent_set(
    graph: UndirectedGraph,
    weights: Mapping[Hashable, float],
    rng: random.Random,
    jitter: float,
) -> Set[Hashable]:
    available: Set[Hashable] = set(graph.vertices)
    chosen: Set[Hashable] = set()

    while available:
        def score(vertex: Hashable) -> float:
            degree = sum(1 for neighbor in graph.adjacency[vertex] if neighbor in available)
            base = weights.get(vertex, 0.0) / (degree + 1.0)
            return base + jitter * rng.random()

        pivot = max(available, key=score)
        chosen.add(pivot)
        forbidden = set(graph.adjacency[pivot])
        forbidden.add(pivot)
        available.difference_update(forbidden)

    for vertex in graph.vertices:
        if vertex in chosen:
            continue
        if all((member not in graph.adjacency[vertex]) for member in chosen):
            chosen.add(vertex)
    return chosen


def heuristic_mis_entropy_coloring(
    graph: UndirectedGraph,
    vertex_pmf: Mapping[Hashable, float],
    random_restarts: int = 16,
    seed: int = 0,
) -> ColoringResult:
    """Heuristic min-entropy coloring inspired by repeated MIS extraction.

    This follows the idea in Section VI-B3: repeatedly find a large independent
    set (proxy for a high-probability color class), assign one color, remove it,
    and iterate.
    """
    if len(graph.vertices) == 0:
        return ColoringResult(coloring={}, entropy_bits=0.0, method="heuristic_mis")

    weights = _normalize_vertex_pmf(graph, vertex_pmf)
    rng = random.Random(seed)

    remaining: Set[Hashable] = set(graph.vertices)
    coloring: Dict[Hashable, int] = {}
    next_color = 0

    while remaining:
        subgraph = graph.induced_subgraph(remaining)
        best_set: Set[Hashable] = set()
        best_weight = -1.0

        for _ in range(max(1, random_restarts)):
            candidate = _greedy_weighted_independent_set(
                subgraph,
                weights,
                rng=rng,
                jitter=1e-6,
            )
            candidate_weight = sum(weights.get(v, 0.0) for v in candidate)
            if candidate_weight > best_weight:
                best_weight = candidate_weight
                best_set = candidate

        if not best_set:
            singleton = max(remaining, key=lambda v: weights.get(v, 0.0))
            best_set = {singleton}

        for vertex in best_set:
            coloring[vertex] = next_color
        remaining.difference_update(best_set)
        next_color += 1

    entropy_bits = color_entropy(coloring, weights)
    return ColoringResult(
        coloring=coloring,
        entropy_bits=entropy_bits,
        method="heuristic_mis",
    )


def minimum_entropy_coloring(
    graph: UndirectedGraph,
    vertex_pmf: Mapping[Hashable, float],
    exact_max_vertices: int = 12,
    random_restarts: int = 16,
    seed: int = 0,
) -> ColoringResult:
    """Select exact or heuristic method based on graph size."""
    if len(graph.vertices) <= exact_max_vertices:
        return exact_min_entropy_coloring(
            graph=graph,
            vertex_pmf=vertex_pmf,
            max_vertices=exact_max_vertices,
        )
    return heuristic_mis_entropy_coloring(
        graph=graph,
        vertex_pmf=vertex_pmf,
        random_restarts=random_restarts,
        seed=seed,
    )

