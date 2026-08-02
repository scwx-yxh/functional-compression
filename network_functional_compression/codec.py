"""Functional encoder/decoder pipeline built from source colorings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Hashable, Mapping, Sequence, Tuple

from .ccc import check_coloring_connectivity_condition
from .probability import _eval_function, normalize_pmf


@dataclass(frozen=True)
class FunctionalCodec:
    """Deterministic color-based encoder/decoder for one-stage functional compression."""

    colorings: Tuple[Mapping[Hashable, int], ...]
    lookup_table: Mapping[Tuple[int, ...], Hashable]

    def encode(self, point: Tuple[Hashable, ...]) -> Tuple[int, ...]:
        return tuple(self.colorings[i][point[i]] for i in range(len(self.colorings)))

    def decode(self, color_tuple: Tuple[int, ...]) -> Hashable:
        return self.lookup_table[color_tuple]

    def compute(self, point: Tuple[Hashable, ...]) -> Hashable:
        return self.decode(self.encode(point))

    def encode_sequence(
        self,
        source_blocks: Sequence[Sequence[Hashable]],
    ) -> Tuple[Tuple[int, ...], ...]:
        """Encode source-wise length-n blocks into source-wise color blocks."""
        if len(source_blocks) != len(self.colorings):
            raise ValueError(f"Expected {len(self.colorings)} source blocks.")
        blocklengths = {len(block) for block in source_blocks}
        if len(blocklengths) != 1:
            raise ValueError("All source blocks must have the same blocklength.")
        return tuple(
            tuple(self.colorings[source_index][symbol] for symbol in block)
            for source_index, block in enumerate(source_blocks)
        )

    def decode_sequence(
        self,
        color_blocks: Sequence[Sequence[int]],
    ) -> Tuple[Hashable, ...]:
        """Decode source-wise color blocks into a block of function values."""
        if len(color_blocks) != len(self.colorings):
            raise ValueError(f"Expected {len(self.colorings)} color blocks.")
        blocklengths = {len(block) for block in color_blocks}
        if len(blocklengths) != 1:
            raise ValueError("All color blocks must have the same blocklength.")
        blocklength = next(iter(blocklengths))
        return tuple(
            self.decode(
                tuple(
                    color_blocks[source_index][t]
                    for source_index in range(len(color_blocks))
                )
            )
            for t in range(blocklength)
        )

    def compute_sequence(
        self,
        source_blocks: Sequence[Sequence[Hashable]],
    ) -> Tuple[Hashable, ...]:
        """Encode and decode a source block through the functional codec."""
        return self.decode_sequence(self.encode_sequence(source_blocks))

    def color_partitions(self) -> Tuple[Dict[int, Tuple[Hashable, ...]], ...]:
        """Return per-source color classes.

        For source i, output maps:
            color_id -> tuple of source symbols that share that color.
        """
        return build_color_partitions(self.colorings)

    def inference_function(
        self,
        strict: bool = True,
        default: Hashable | None = None,
    ) -> Callable[[Tuple[int, ...]], Hashable | None]:
        """Create a decoder inference function g(c_1,...,c_M) -> f.

        - strict=True: raises KeyError for unseen color tuples.
        - strict=False: returns `default` for unseen color tuples.
        """
        return build_inference_function(self, strict=strict, default=default)


def build_color_partitions(
    colorings: Sequence[Mapping[Hashable, int]],
) -> Tuple[Dict[int, Tuple[Hashable, ...]], ...]:
    """Build source-wise color classes from source colorings."""
    partitions = []
    for coloring in colorings:
        grouped: Dict[int, list[Hashable]] = {}
        for symbol, color in coloring.items():
            grouped.setdefault(color, []).append(symbol)
        normalized = {
            color: tuple(sorted(symbols, key=repr))
            for color, symbols in grouped.items()
        }
        partitions.append(normalized)
    return tuple(partitions)


def build_inference_function(
    codec: "FunctionalCodec",
    strict: bool = True,
    default: Hashable | None = None,
) -> Callable[[Tuple[int, ...]], Hashable | None]:
    """Build inference rule g: color tuple -> function value."""
    lookup = dict(codec.lookup_table)

    def infer(color_tuple: Tuple[int, ...]) -> Hashable | None:
        if strict:
            return lookup[color_tuple]
        return lookup.get(color_tuple, default)

    return infer


def build_functional_codec(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    colorings: Sequence[Mapping[Hashable, int]],
    func: Callable[..., Hashable],
    enforce_ccc: bool = True,
) -> FunctionalCodec:
    """Build lookup-table decoder from source colorings.

    If `enforce_ccc=True`, a failed C.C.C. check raises an error before lookup
    table construction.
    """
    normalized = normalize_pmf(joint_pmf)
    num_sources = len(next(iter(normalized)))
    if len(colorings) != num_sources:
        raise ValueError(
            f"Expected {num_sources} source colorings, received {len(colorings)}."
        )

    if enforce_ccc:
        ccc_report = check_coloring_connectivity_condition(normalized, colorings, func)
        if not ccc_report.satisfies_ccc:
            first = ccc_report.failing_classes[0]
            raise ValueError(
                "C.C.C. failed; decoder would be ambiguous. "
                f"First failing class={first.color_signature}, reason={first.reason}"
            )

    lookup: Dict[Tuple[int, ...], Hashable] = {}
    for point, p in normalized.items():
        if p <= 0.0:
            continue
        colors = tuple(colorings[i][point[i]] for i in range(num_sources))
        value = _eval_function(func, point)
        if colors in lookup and lookup[colors] != value:
            raise ValueError(
                "Ambiguous lookup-table entry encountered. "
                f"Colors {colors} map to both {lookup[colors]!r} and {value!r}."
            )
        lookup[colors] = value

    return FunctionalCodec(colorings=tuple(colorings), lookup_table=lookup)


def exact_error_rate(
    joint_pmf: Mapping[Tuple[Hashable, ...], float],
    codec: FunctionalCodec,
    func: Callable[..., Hashable],
) -> float:
    """Compute exact error probability over finite support."""
    normalized = normalize_pmf(joint_pmf)
    error = 0.0
    for point, p in normalized.items():
        if p <= 0.0:
            continue
        estimate = codec.compute(point)
        target = _eval_function(func, point)
        if estimate != target:
            error += p
    return error
