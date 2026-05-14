"""Lightweight undirected graph primitives used by compression algorithms."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Hashable, Iterable, Mapping, MutableMapping, Set, Tuple


def _unique_in_order(values: Iterable[Hashable]) -> Tuple[Hashable, ...]:
    return tuple(dict.fromkeys(values))


@dataclass
class UndirectedGraph:
    """Simple adjacency-set graph with hashable vertices."""

    vertices: Tuple[Hashable, ...]
    _adjacency: MutableMapping[Hashable, Set[Hashable]]

    def __init__(self, vertices: Iterable[Hashable]):
        unique_vertices = _unique_in_order(vertices)
        self.vertices = unique_vertices
        self._adjacency = {v: set() for v in self.vertices}

    @property
    def adjacency(self) -> Mapping[Hashable, Set[Hashable]]:
        return self._adjacency

    def copy(self) -> "UndirectedGraph":
        new_graph = UndirectedGraph(self.vertices)
        for vertex, neighbors in self._adjacency.items():
            new_graph._adjacency[vertex].update(neighbors)
        return new_graph

    def add_edge(self, u: Hashable, v: Hashable) -> None:
        if u == v:
            return
        if u not in self._adjacency:
            raise KeyError(f"Vertex {u!r} is not in the graph.")
        if v not in self._adjacency:
            raise KeyError(f"Vertex {v!r} is not in the graph.")
        self._adjacency[u].add(v)
        self._adjacency[v].add(u)

    def has_edge(self, u: Hashable, v: Hashable) -> bool:
        if u == v:
            return False
        return v in self._adjacency.get(u, set())

    def neighbors(self, vertex: Hashable) -> Set[Hashable]:
        if vertex not in self._adjacency:
            raise KeyError(f"Vertex {vertex!r} is not in the graph.")
        return set(self._adjacency[vertex])

    def degree(self, vertex: Hashable) -> int:
        return len(self.neighbors(vertex))

    def edges(self) -> Set[Tuple[Hashable, Hashable]]:
        edge_set: Set[Tuple[Hashable, Hashable]] = set()
        for u in self.vertices:
            for v in self._adjacency[u]:
                if (v, u) in edge_set:
                    continue
                edge_set.add((u, v))
        return edge_set

    def induced_subgraph(self, subset: Iterable[Hashable]) -> "UndirectedGraph":
        subset_tuple = _unique_in_order(subset)
        subset_set = set(subset_tuple)
        graph = UndirectedGraph(subset_tuple)
        for u in subset_tuple:
            if u not in self._adjacency:
                raise KeyError(f"Vertex {u!r} is not in the graph.")
            for v in self._adjacency[u]:
                if v in subset_set:
                    graph.add_edge(u, v)
        return graph

    def without_vertices(self, removed: Iterable[Hashable]) -> "UndirectedGraph":
        removed_set = set(removed)
        kept_vertices = [v for v in self.vertices if v not in removed_set]
        return self.induced_subgraph(kept_vertices)

