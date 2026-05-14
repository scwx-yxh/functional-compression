"""Probability helpers for finite-alphabet PMFs."""

from __future__ import annotations

import math
from typing import Callable, Dict, Hashable, Iterable, Mapping, Sequence, Tuple

PMF = Dict[Tuple[Hashable, ...], float]


def normalize_pmf(pmf: Mapping[Tuple[Hashable, ...], float]) -> PMF:
    """Return a normalized copy of a finite PMF.

    Zero-probability entries are dropped.
    """
    filtered: PMF = {k: float(v) for k, v in pmf.items() if float(v) > 0.0}
    total = sum(filtered.values())
    if total <= 0.0:
        raise ValueError("PMF has non-positive total probability.")
    return {k: v / total for k, v in filtered.items()}


def entropy(pmf: Mapping[Tuple[Hashable, ...], float]) -> float:
    """Shannon entropy in bits."""
    result = 0.0
    for p in pmf.values():
        if p <= 0.0:
            continue
        result -= p * math.log2(p)
    return result


def infer_alphabets(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    num_sources: int | None = None,
) -> Tuple[Tuple[Hashable, ...], ...]:
    """Infer source alphabets from the support of a joint PMF."""
    if not joint_pmf:
        raise ValueError("joint_pmf cannot be empty.")

    key_len = len(next(iter(joint_pmf)))
    if num_sources is None:
        num_sources = key_len
    if key_len != num_sources:
        raise ValueError(
            f"Joint PMF key length ({key_len}) does not match num_sources ({num_sources})."
        )

    symbols = [dict() for _ in range(num_sources)]
    for point, p in joint_pmf.items():
        if p <= 0.0:
            continue
        for idx, value in enumerate(point):
            symbols[idx][value] = True
    return tuple(tuple(bucket.keys()) for bucket in symbols)


def marginalize(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    indices: Sequence[int],
) -> PMF:
    """Marginalize a joint PMF to a tuple over selected coordinates."""
    if not joint_pmf:
        raise ValueError("joint_pmf cannot be empty.")
    if not indices:
        raise ValueError("indices cannot be empty.")

    normalized = normalize_pmf(joint_pmf)
    out: PMF = {}
    for point, p in normalized.items():
        projected = tuple(point[i] for i in indices)
        out[projected] = out.get(projected, 0.0) + p
    return out


def single_source_marginal(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    source_index: int,
) -> Dict[Hashable, float]:
    """Marginal PMF for one source coordinate."""
    marginal = marginalize(joint_pmf, [source_index])
    return {k[0]: p for k, p in marginal.items()}


def _eval_function(
    func: Callable[..., Hashable],
    point: "Tuple[Hashable, ...]",
) -> Hashable:
    try:
        return func(*point)
    except TypeError:
        return func(point)


def powerset_nonempty(indices: Sequence[int]) -> Tuple[Tuple[int, ...], ...]:
    """All non-empty subsets of indices, ordered by size then lexicographic."""
    items = tuple(indices)
    out = []
    n = len(items)
    for mask in range(1, 1 << n):
        subset = tuple(items[idx] for idx in range(n) if mask & (1 << idx))
        out.append(subset)
    out.sort(key=lambda s: (len(s), s))
    return tuple(out)

