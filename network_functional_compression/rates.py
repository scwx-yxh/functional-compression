"""Rate calculations for one-stage functional compression."""

from __future__ import annotations

from typing import Dict, Hashable, Mapping, Sequence, Tuple

from .probability import entropy, marginalize, normalize_pmf, powerset_nonempty


def induced_color_joint_pmf(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
) -> Dict[Tuple[int, ...], float]:
    """Joint PMF over color random variables induced by source colorings."""
    normalized = normalize_pmf(joint_pmf)
    num_sources = len(next(iter(normalized)))
    if len(colorings) != num_sources:
        raise ValueError(
            f"Expected {num_sources} colorings, received {len(colorings)}."
        )

    color_joint: Dict[Tuple[int, ...], float] = {}
    for point, p in normalized.items():
        color_point = tuple(colorings[i][point[i]] for i in range(num_sources))
        color_joint[color_point] = color_joint.get(color_point, 0.0) + p
    return color_joint


def theorem33_rate_constraints(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
) -> Dict[Tuple[int, ...], float]:
    """Compute subset bounds for Theorem 33 style inequalities.

    For every non-empty S: sum_{i in S} R_i >= H(C_S | C_Sc),
    where C_i are coloring random variables induced by the chosen colorings.

    This is a practical single-letter implementation (n=1).
    """
    color_joint = induced_color_joint_pmf(joint_pmf, colorings)
    num_sources = len(next(iter(color_joint)))
    all_indices = tuple(range(num_sources))

    constraints: Dict[Tuple[int, ...], float] = {}
    h_all = entropy(color_joint)
    for subset in powerset_nonempty(all_indices):
        complement = tuple(i for i in all_indices if i not in subset)
        if not complement:
            h_complement = 0.0
        else:
            h_complement = entropy(marginalize(color_joint, complement))
        constraints[subset] = h_all - h_complement
    return constraints


def two_source_rate_bounds(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
) -> Dict[str, float]:
    """Convenience bounds for k=2."""
    constraints = theorem33_rate_constraints(joint_pmf, colorings)
    expected_keys = {(0,), (1,), (0, 1)}
    if set(constraints.keys()) != expected_keys:
        raise ValueError("two_source_rate_bounds requires exactly two sources.")
    return {
        "R1_min": constraints[(0,)],
        "R2_min": constraints[(1,)],
        "R1_plus_R2_min": constraints[(0, 1)],
    }

