"""Construct a valid-coloring case that fails C.C.C. (paper Figure-12 style)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running from source tree without installing the package.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from network_functional_compression import (
    build_functional_codec,
    check_coloring_connectivity_condition,
)


def target_function(x1: int, x2: int) -> int:
    # Different values at (0, 0) and (1, 1).
    return 0 if (x1, x2) == (0, 0) else 1


def main() -> None:
    # Only diagonal support points are non-zero:
    # (0, 0), (1, 1). They are disconnected in the support grid.
    joint_pmf = {
        (0, 0): 0.5,
        (0, 1): 0.0,
        (1, 0): 0.0,
        (1, 1): 0.5,
    }

    # All symbols share one color (valid when characteristic graphs have no edges).
    colorings = [{0: 0, 1: 0}, {0: 0, 1: 0}]

    report = check_coloring_connectivity_condition(joint_pmf, colorings, target_function)
    print(f"C.C.C. satisfied: {report.satisfies_ccc}")
    for failing in report.failing_classes:
        print(f"Failing class {failing.color_signature}: {failing.reason}")
        print(f"Points: {failing.points}")
        print(f"Component function values: {failing.component_function_values}")

    try:
        build_functional_codec(
            joint_pmf=joint_pmf,
            colorings=colorings,
            func=target_function,
            enforce_ccc=True,
        )
    except ValueError as exc:
        print("Codec construction correctly rejected this coloring:")
        print(exc)


if __name__ == "__main__":
    main()
