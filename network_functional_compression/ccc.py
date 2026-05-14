"""Coloring Connectivity Condition (C.C.C.) checks."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Callable, Dict, Hashable, Mapping, Sequence, Tuple

from .probability import _eval_function, normalize_pmf


def _hamming_distance_one(
    point_a: Tuple[Hashable, ...],
    point_b: Tuple[Hashable, ...],
) -> bool:
    if len(point_a) != len(point_b):
        return False
    differences = 0
    for a, b in zip(point_a, point_b):
        if a != b:
            differences += 1
            if differences > 1:
                return False
    return differences == 1


@dataclass(frozen=True)
class JointClassReport:
    """Diagnostics for one joint coloring class."""

    color_signature: Tuple[int, ...]
    points: Tuple[Tuple[Hashable, ...], ...]
    num_components: int
    component_function_values: Tuple[Tuple[Hashable, ...], ...]
    satisfies_ccc: bool
    reason: str


@dataclass(frozen=True)
class CccReport:
    """Aggregate C.C.C. verdict and diagnostics."""

    satisfies_ccc: bool
    failing_classes: Tuple[JointClassReport, ...]
    joint_classes: Tuple[JointClassReport, ...]


def _connected_components(
    points: Sequence[Tuple[Hashable, ...]],
) -> Tuple[Tuple[Tuple[Hashable, ...], ...], ...]:
    adjacency: Dict[int, set[int]] = {idx: set() for idx in range(len(points))}

    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            if _hamming_distance_one(points[i], points[j]):
                adjacency[i].add(j)
                adjacency[j].add(i)

    visited = set()
    components = []
    for start in range(len(points)):
        if start in visited:
            continue
        queue = deque([start])
        visited.add(start)
        component_indices = []
        while queue:
            cur = queue.popleft()
            component_indices.append(cur)
            for nxt in adjacency[cur]:
                if nxt in visited:
                    continue
                visited.add(nxt)
                queue.append(nxt)
        component_points = tuple(points[idx] for idx in component_indices)
        components.append(component_points)
    return tuple(components)


def check_coloring_connectivity_condition(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
    func: Callable[..., Hashable],
) -> CccReport:
    """Verify C.C.C. for given source colorings.

    Practical implementation of Definition 23/24 on n=1 source symbols.
    """
    normalized = normalize_pmf(joint_pmf)
    points = [point for point, p in normalized.items() if p > 0.0]
    if not points:
        raise ValueError("joint_pmf has no positive-probability points.")

    num_sources = len(points[0])
    if len(colorings) != num_sources:
        raise ValueError(
            f"Expected {num_sources} source colorings, received {len(colorings)}."
        )

    grouped: Dict[Tuple[int, ...], list[Tuple[Hashable, ...]]] = defaultdict(list)
    for point in points:
        signature = tuple(colorings[i][point[i]] for i in range(num_sources))
        grouped[signature].append(point)

    class_reports = []
    for signature, class_points in grouped.items():
        components = _connected_components(class_points)
        component_values = []
        component_constant = True

        for component in components:
            values = sorted({_eval_function(func, point) for point in component}, key=repr)
            component_values.append(tuple(values))
            if len(values) != 1:
                component_constant = False

        disconnected_values = {values[0] for values in component_values if values}
        all_disconnected_equal = len(disconnected_values) <= 1

        satisfies = component_constant and all_disconnected_equal
        reason = "ok"
        if not component_constant:
            reason = "A connected component maps to multiple function values."
        elif len(components) > 1 and not all_disconnected_equal:
            reason = (
                "Disconnected parts of a joint coloring class map to different function values."
            )

        class_reports.append(
            JointClassReport(
                color_signature=signature,
                points=tuple(class_points),
                num_components=len(components),
                component_function_values=tuple(component_values),
                satisfies_ccc=satisfies,
                reason=reason,
            )
        )

    failing = tuple(report for report in class_reports if not report.satisfies_ccc)
    return CccReport(
        satisfies_ccc=len(failing) == 0,
        failing_classes=failing,
        joint_classes=tuple(class_reports),
    )

