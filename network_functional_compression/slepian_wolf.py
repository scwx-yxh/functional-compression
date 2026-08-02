"""Finite-blocklength Slepian-Wolf coding by binning and ML decoding."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, Hashable, Mapping, Sequence, Tuple

from .blocklength import iid_block_joint_pmf, source_sequence_alphabets
from .probability import infer_alphabets, normalize_pmf
from .rates import induced_color_joint_pmf


Sequence = Tuple[Hashable, ...]
JointBlock = Tuple[Sequence, ...]


def bin_counts_from_rates(rates: Sequence[float], blocklength: int) -> Tuple[int, ...]:
    """Convert per-symbol rates to integer bin counts for length-n blocks."""
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")
    counts = []
    for rate in rates:
        if rate < 0.0:
            raise ValueError("rates must be non-negative.")
        counts.append(max(1, math.ceil(2 ** (float(rate) * blocklength))))
    return tuple(counts)


def _normalize_block(block: Sequence[Hashable], blocklength: int) -> Sequence:
    out = tuple(block)
    if len(out) != blocklength:
        raise ValueError(f"Expected blocklength {blocklength}, received {len(out)}.")
    return out


def _normalize_joint_block(source_blocks: Sequence[Sequence[Hashable]], blocklength: int) -> JointBlock:
    return tuple(_normalize_block(block, blocklength) for block in source_blocks)


def _build_bin_map(
    sequences: Sequence[Sequence],
    bin_count: int,
    strategy: str,
    rng: random.Random,
) -> Dict[Sequence, int]:
    if bin_count <= 0:
        raise ValueError("bin counts must be positive.")

    ordered = tuple(sorted((tuple(seq) for seq in sequences), key=repr))
    if strategy == "random":
        return {sequence: rng.randrange(bin_count) for sequence in ordered}
    if strategy == "balanced":
        return {sequence: idx % bin_count for idx, sequence in enumerate(ordered)}
    if strategy == "identity":
        if bin_count < len(ordered):
            raise ValueError(
                f"Identity binning needs at least {len(ordered)} bins, got {bin_count}."
            )
        return {sequence: idx for idx, sequence in enumerate(ordered)}
    raise ValueError("binning must be one of: 'random', 'balanced', 'identity'.")


@dataclass(frozen=True)
class SlepianWolfCode:
    """Distributed finite-blocklength Slepian-Wolf binning code.

    ``bin_maps[i]`` is the encoder for source/color stream ``i``.  The decoder
    receives one bin index per stream and returns the maximum-likelihood joint
    block among all candidates matching those bins.
    """

    alphabets: Tuple[Tuple[Hashable, ...], ...]
    blocklength: int
    bin_counts: Tuple[int, ...]
    bin_maps: Tuple[Mapping[Sequence, int], ...]
    joint_block_pmf: Mapping[JointBlock, float]

    @property
    def num_sources(self) -> int:
        return len(self.alphabets)

    @property
    def rates_bits_per_symbol(self) -> Tuple[float, ...]:
        return tuple(math.log2(count) / self.blocklength for count in self.bin_counts)

    def encode_source(self, source_index: int, block: Sequence[Hashable]) -> int:
        """Encode one source/color block to its bin index."""
        if source_index < 0 or source_index >= self.num_sources:
            raise ValueError(f"Invalid source_index {source_index}.")
        normalized = _normalize_block(block, self.blocklength)
        try:
            return self.bin_maps[source_index][normalized]
        except KeyError as exc:
            raise KeyError(f"Unknown block for source {source_index}: {normalized!r}") from exc

    def encode(self, source_blocks: Sequence[Sequence[Hashable]]) -> Tuple[int, ...]:
        """Encode all source/color blocks independently."""
        normalized = _normalize_joint_block(source_blocks, self.blocklength)
        if len(normalized) != self.num_sources:
            raise ValueError(f"Expected {self.num_sources} source blocks.")
        return tuple(self.encode_source(idx, block) for idx, block in enumerate(normalized))

    def candidates(self, bin_tuple: Sequence[int]) -> Tuple[Tuple[JointBlock, float], ...]:
        """All positive-probability joint blocks matching a received bin tuple."""
        bins = tuple(int(value) for value in bin_tuple)
        if len(bins) != self.num_sources:
            raise ValueError(f"Expected {self.num_sources} bin indices.")

        out = []
        for joint_block, probability in self.joint_block_pmf.items():
            if all(
                self.bin_maps[source_index][joint_block[source_index]] == bins[source_index]
                for source_index in range(self.num_sources)
            ):
                out.append((joint_block, probability))
        out.sort(key=lambda item: (-item[1], repr(item[0])))
        return tuple(out)

    def decode(self, bin_tuple: Sequence[int]) -> JointBlock:
        """Maximum-likelihood Slepian-Wolf decoder."""
        candidates = self.candidates(bin_tuple)
        if not candidates:
            raise KeyError(f"No positive-probability block matches bins {tuple(bin_tuple)!r}.")
        return candidates[0][0]


def build_slepian_wolf_code(
    single_letter_joint_pmf: Mapping[Tuple[Hashable, ...], float],
    blocklength: int,
    bin_counts: Sequence[int] | None = None,
    rates: Sequence[float] | None = None,
    alphabets: Sequence[Sequence[Hashable]] | None = None,
    seed: int = 0,
    binning: str = "random",
    max_joint_sequences: int = 1_000_000,
) -> SlepianWolfCode:
    """Build a finite-blocklength Slepian-Wolf code for a joint source PMF."""
    if blocklength <= 0:
        raise ValueError("blocklength must be positive.")
    if (bin_counts is None) == (rates is None):
        raise ValueError("Provide exactly one of bin_counts or rates.")

    normalized = normalize_pmf(single_letter_joint_pmf)
    num_sources = len(next(iter(normalized)))
    if alphabets is None:
        alphabets = infer_alphabets(normalized, num_sources)
    alphabets_tuple = tuple(tuple(alphabet) for alphabet in alphabets)
    if len(alphabets_tuple) != num_sources:
        raise ValueError("alphabets must have one entry per source.")

    if rates is not None:
        bin_counts_tuple = bin_counts_from_rates(rates, blocklength)
    else:
        bin_counts_tuple = tuple(int(count) for count in bin_counts or ())
    if len(bin_counts_tuple) != num_sources:
        raise ValueError(f"Expected {num_sources} bin counts.")
    if any(count <= 0 for count in bin_counts_tuple):
        raise ValueError("bin counts must be positive.")

    sequence_alphabets = source_sequence_alphabets(alphabets_tuple, blocklength)
    rng = random.Random(seed)
    bin_maps = tuple(
        _build_bin_map(
            sequences=sequence_alphabets[source_index],
            bin_count=bin_counts_tuple[source_index],
            strategy=binning,
            rng=rng,
        )
        for source_index in range(num_sources)
    )

    joint_block_pmf = iid_block_joint_pmf(
        normalized,
        blocklength=blocklength,
        alphabets=alphabets_tuple,
        max_joint_sequences=max_joint_sequences,
    )
    return SlepianWolfCode(
        alphabets=alphabets_tuple,
        blocklength=blocklength,
        bin_counts=bin_counts_tuple,
        bin_maps=bin_maps,
        joint_block_pmf=joint_block_pmf,
    )


def build_color_slepian_wolf_code(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
    blocklength: int,
    bin_counts: Sequence[int] | None = None,
    rates: Sequence[float] | None = None,
    seed: int = 0,
    binning: str = "random",
    max_joint_sequences: int = 1_000_000,
) -> SlepianWolfCode:
    """Build a Slepian-Wolf code for color random variables induced by colorings."""
    color_joint = induced_color_joint_pmf(joint_pmf, colorings)
    return build_slepian_wolf_code(
        single_letter_joint_pmf=color_joint,
        blocklength=blocklength,
        bin_counts=bin_counts,
        rates=rates,
        seed=seed,
        binning=binning,
        max_joint_sequences=max_joint_sequences,
    )


def exact_slepian_wolf_error_rate(code: SlepianWolfCode) -> float:
    """Exact probability that ML decoding does not recover the joint block."""
    error = 0.0
    for joint_block, probability in code.joint_block_pmf.items():
        decoded = code.decode(code.encode(joint_block))
        if decoded != joint_block:
            error += probability
    return error
