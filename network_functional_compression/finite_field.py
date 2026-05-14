"""Finite-field style helpers for whiteboard formulations over Z_q."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Callable, Dict, Mapping, Sequence, Tuple


@dataclass(frozen=True)
class PolynomialTerm:
    """One polynomial term.

    Represents:
      coefficient * product_{k}(beta_{support[k]} * x_{support[k]}^{powers[k]})
    with arithmetic modulo q.

    If `powers` is omitted, all powers default to 1.
    If `betas` is omitted, the global `betas` argument of `polynomial_mod_q`
    is used for this term.
    """

    coefficient: int
    support: Tuple[int, ...]
    powers: Tuple[int, ...] | None = None
    betas: Tuple[int, ...] | None = None


def _normalize_mod(value: int, q: int) -> int:
    if q <= 1:
        raise ValueError("q must be >= 2.")
    return value % q


def uniform_independent_joint_pmf(num_sources: int, q: int) -> Dict[Tuple[int, ...], float]:
    """Joint PMF for i.i.d. uniform sources X_i in Z_q."""
    if num_sources <= 0:
        raise ValueError("num_sources must be positive.")
    if q <= 1:
        raise ValueError("q must be >= 2.")
    support = list(product(range(q), repeat=num_sources))
    p = 1.0 / len(support)
    return {point: p for point in support}


def linear_mod_q(alphas: Sequence[int], q: int) -> Callable[..., int]:
    """f(x) = sum_i alpha_i * x_i mod q."""
    alpha_tuple = tuple(_normalize_mod(a, q) for a in alphas)
    if not alpha_tuple:
        raise ValueError("alphas cannot be empty.")

    def func(*values: int) -> int:
        if len(values) != len(alpha_tuple):
            raise ValueError(
                f"Expected {len(alpha_tuple)} inputs, received {len(values)}."
            )
        total = 0
        for alpha, value in zip(alpha_tuple, values):
            total += alpha * _normalize_mod(int(value), q)
        return total % q

    return func


def product_mod_q(betas: Sequence[int], q: int) -> Callable[..., int]:
    """f(x) = product_i (beta_i * x_i) mod q."""
    beta_tuple = tuple(_normalize_mod(b, q) for b in betas)
    if not beta_tuple:
        raise ValueError("betas cannot be empty.")

    def func(*values: int) -> int:
        if len(values) != len(beta_tuple):
            raise ValueError(
                f"Expected {len(beta_tuple)} inputs, received {len(values)}."
            )
        out = 1
        for beta, value in zip(beta_tuple, values):
            out = (out * ((beta * _normalize_mod(int(value), q)) % q)) % q
        return out

    return func


def polynomial_mod_q(
    num_sources: int,
    q: int,
    terms: Sequence[PolynomialTerm],
    betas: Sequence[int] | None = None,
    alphas: Sequence[int] | None = None,
) -> Callable[..., int]:
    """Build polynomial function shown on the whiteboard, modulo q.

    Formula implemented:
      f(x_1,...,x_M) = sum_j alpha_j * prod_{i in S_j} (beta_{j,i} * x_i^{p_{j,i}}) mod q
    where each term j is represented by:
      PolynomialTerm(coefficient=alpha_j, support=S_j, powers=(p_{j,i}), betas=(beta_{j,i}))

    Backward-compatible behavior:
      PolynomialTerm(coefficient=..., support=...) implies all powers are 1.

    About lengths:
    - Jmax = len(terms).
    - If `alphas` is provided, len(alphas) must equal Jmax and overrides each
      term's `coefficient`.
    - `betas` may be either:
      1) len == num_sources (global beta_i per source; previous behavior), or
      2) len == Jmax (term-scale beta_j, multiplied into alpha_j).
    """
    if num_sources <= 0:
        raise ValueError("num_sources must be positive.")
    if not terms:
        raise ValueError("terms cannot be empty.")
    jmax = len(terms)

    if alphas is not None and len(alphas) != jmax:
        raise ValueError(f"Expected {jmax} alpha values, received {len(alphas)}.")

    global_beta_tuple: Tuple[int, ...] = tuple(1 for _ in range(num_sources))
    term_beta_tuple: Tuple[int, ...] = tuple(1 for _ in range(jmax))
    if betas is not None:
        if len(betas) == num_sources:
            global_beta_tuple = tuple(_normalize_mod(value, q) for value in betas)
        elif len(betas) == jmax:
            term_beta_tuple = tuple(_normalize_mod(value, q) for value in betas)
        else:
            raise ValueError(
                "betas must have length equal to either num_sources or Jmax "
                f"(got {len(betas)}, expected {num_sources} or {jmax})."
            )

    normalized_terms = []
    for term_index, term in enumerate(terms):
        support = tuple(sorted(set(term.support)))
        for index in support:
            if index < 0 or index >= num_sources:
                raise ValueError(
                    f"Support index {index} out of range [0, {num_sources - 1}]."
                )
        if term.powers is None:
            powers = tuple(1 for _ in support)
        else:
            if len(term.powers) != len(term.support):
                raise ValueError(
                    "When provided, powers must align with the original support length."
                )
            power_map = {index: int(power) for index, power in zip(term.support, term.powers)}
            powers = tuple(power_map[index] for index in support)
            if any(power < 0 for power in powers):
                raise ValueError("All powers must be non-negative integers.")

        local_betas = None
        if term.betas is not None:
            if len(term.betas) != len(term.support):
                raise ValueError(
                    "When provided, term.betas must align with the original support length."
                )
            beta_map = {
                index: _normalize_mod(int(beta), q)
                for index, beta in zip(term.support, term.betas)
            }
            local_betas = tuple(beta_map[index] for index in support)

        coefficient = _normalize_mod(term.coefficient, q)
        if alphas is not None:
            coefficient = _normalize_mod(int(alphas[term_index]), q)
        coefficient = _normalize_mod(coefficient * term_beta_tuple[term_index], q)

        normalized_terms.append(
            PolynomialTerm(
                coefficient=coefficient,
                support=support,
                powers=powers,
                betas=local_betas,
            )
        )
    normalized_terms = tuple(normalized_terms)

    def func(*values: int) -> int:
        if len(values) != num_sources:
            raise ValueError(f"Expected {num_sources} inputs, received {len(values)}.")
        x_tuple = tuple(_normalize_mod(int(value), q) for value in values)
        total = 0
        for term in normalized_terms:
            product_value = 1
            term_betas = (
                term.betas
                if term.betas is not None
                else tuple(global_beta_tuple[index] for index in term.support)
            )
            for index, power, beta_value in zip(term.support, term.powers or (), term_betas):
                x_power = pow(x_tuple[index], int(power), q)
                product_value = (
                    product_value * ((beta_value * x_power) % q)
                ) % q
            total = (total + term.coefficient * product_value) % q
        return total

    return func


def evaluate_on_support(
    joint_pmf: Mapping[Tuple[int, ...], float],
    func: Callable[..., int],
) -> Dict[Tuple[int, ...], int]:
    """Evaluate f on all positive-probability support points."""
    out: Dict[Tuple[int, ...], int] = {}
    for point, p in joint_pmf.items():
        if p <= 0.0:
            continue
        out[point] = int(func(*point))
    return out
