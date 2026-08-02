"""Extended experiments for the project paper.

These runs focus on effects that are useful to discuss in a short paper:
function sparsity, algebraic symmetries, non-uniform sources, and the exact
to heuristic coloring transition.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Callable, Dict, Mapping, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from network_functional_compression import (
    PolynomialTerm,
    linear_mod_q,
    polynomial_mod_q,
    run_functional_compression,
    uniform_independent_joint_pmf,
)
from network_functional_compression.probability import entropy


@dataclass(frozen=True)
class ExtendedCase:
    name: str
    q: int
    m: int
    joint_pmf_builder: Callable[[], Mapping[Tuple[int, ...], float]]
    func_builder: Callable[[], Callable[..., int]]
    note: str


def independent_joint_pmf(source_pmfs: Sequence[Sequence[float]]) -> Dict[Tuple[int, ...], float]:
    """Build a product PMF from per-source probability vectors."""
    alphabets = [range(len(pmf)) for pmf in source_pmfs]
    joint: Dict[Tuple[int, ...], float] = {}
    for point in product(*alphabets):
        mass = 1.0
        for idx, value in enumerate(point):
            mass *= float(source_pmfs[idx][value])
        joint[point] = mass
    return joint


def subset_square_polynomial(num_sources: int, q: int, active_sources: int) -> Callable[..., int]:
    """f(x)=sum_{i=1}^s alpha_i x_i^2 mod q; inactive sources should collapse."""
    terms = [
        PolynomialTerm(coefficient=(idx + 1), support=(idx,), powers=(2,))
        for idx in range(active_sources)
    ]
    return polynomial_mod_q(num_sources=num_sources, q=q, terms=terms)


def _positive_support_size(joint_pmf: Mapping[Tuple[int, ...], float]) -> int:
    return sum(1 for p in joint_pmf.values() if p > 0.0)


def _color_count(coloring: Mapping[int, int]) -> int:
    return len(set(coloring.values()))


def _color_entropy_sum(run) -> float:
    return sum(result.entropy_bits for result in run.coloring_results)


def run_case(case: ExtendedCase) -> Dict:
    joint_pmf = dict(case.joint_pmf_builder())
    run = run_functional_compression(joint_pmf=joint_pmf, func=case.func_builder())
    all_sources = tuple(range(case.m))
    raw_entropy = entropy(joint_pmf)
    color_joint_entropy = run.rate_constraints[all_sources]
    return {
        "name": case.name,
        "q": case.q,
        "m": case.m,
        "support_size": _positive_support_size(joint_pmf),
        "ccc": run.ccc_report.satisfies_ccc,
        "error_rate": run.error_rate,
        "methods": [result.method for result in run.coloring_results],
        "color_counts": [_color_count(coloring) for coloring in run.colorings],
        "edges_per_graph": [len(graph.edges()) for graph in run.source_graphs],
        "source_entropy_bits": round(raw_entropy, 4),
        "sum_color_entropy_bits": round(_color_entropy_sum(run), 4),
        "sum_rate_lower_bound_bits": round(color_joint_entropy, 4),
        "compression_ratio": round(
            color_joint_entropy / raw_entropy if raw_entropy > 0 else math.nan,
            4,
        ),
        "note": case.note,
    }


def latex_escape(value: str) -> str:
    return (
        value.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("%", "\\%")
        .replace("&", "\\&")
    )


def to_latex_table(rows: Sequence[Dict]) -> str:
    lines = [
        "\\begin{tabular}{llrrrrrrl}\n",
        "\\toprule\n",
        "ID & Status & $q$ & $M$ & $|\\mathrm{supp}|$ & $H(X)$ & $H(C)$ & Ratio & Notes \\\\\n",
        "\\midrule\n",
    ]
    for row in rows:
        case = latex_escape(row["name"])
        note = latex_escape(row["note"])
        status = "pass" if row["ccc"] and row["error_rate"] == 0.0 else "check"
        lines.append(
            f"{case} & {status} & {row['q']} & {row['m']} & {row['support_size']} & "
            f"{row['source_entropy_bits']:.4f} & {row['sum_rate_lower_bound_bits']:.4f} & "
            f"{row['compression_ratio']:.4f} & {note} \\\\\n"
        )
    lines.extend(["\\bottomrule\n", "\\end{tabular}\n"])
    return "".join(lines)


def main() -> None:
    q5_m4 = lambda: uniform_independent_joint_pmf(num_sources=4, q=5)
    skew = [0.60, 0.10, 0.10, 0.10, 0.10]
    cases = [
        ExtendedCase(
            name="X1_dense_linear",
            q=5,
            m=4,
            joint_pmf_builder=q5_m4,
            func_builder=lambda: linear_mod_q([1, 2, 3, 4], q=5),
            note="Dense linear function; no algebraic source merging.",
        ),
        ExtendedCase(
            name="X2_square_1_active",
            q=5,
            m=4,
            joint_pmf_builder=q5_m4,
            func_builder=lambda: subset_square_polynomial(4, 5, 1),
            note="Only one squared source is relevant.",
        ),
        ExtendedCase(
            name="X3_square_2_active",
            q=5,
            m=4,
            joint_pmf_builder=q5_m4,
            func_builder=lambda: subset_square_polynomial(4, 5, 2),
            note="Two relevant squared sources.",
        ),
        ExtendedCase(
            name="X4_square_4_active",
            q=5,
            m=4,
            joint_pmf_builder=q5_m4,
            func_builder=lambda: subset_square_polynomial(4, 5, 4),
            note="All sources relevant, but signs merge under squaring.",
        ),
        ExtendedCase(
            name="X5_square_skewed",
            q=5,
            m=4,
            joint_pmf_builder=lambda: independent_joint_pmf([skew, skew, skew, skew]),
            func_builder=lambda: subset_square_polynomial(4, 5, 4),
            note="Same square function with skewed independent sources.",
        ),
        ExtendedCase(
            name="X6_square_q11_exact",
            q=11,
            m=2,
            joint_pmf_builder=lambda: uniform_independent_joint_pmf(num_sources=2, q=11),
            func_builder=lambda: subset_square_polynomial(2, 11, 2),
            note="Exact coloring remains enabled at eleven vertices.",
        ),
        ExtendedCase(
            name="X7_square_q13_heuristic",
            q=13,
            m=2,
            joint_pmf_builder=lambda: uniform_independent_joint_pmf(num_sources=2, q=13),
            func_builder=lambda: subset_square_polynomial(2, 13, 2),
            note="Automatic switch to MIS heuristic above twelve vertices.",
        ),
    ]

    rows = [run_case(case) for case in cases]
    out_dir = Path(__file__).resolve().parent
    json_path = out_dir / "extended_experiment_results.json"
    tex_path = out_dir / "extended_experiment_results.tex"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    tex_path.write_text(to_latex_table(rows), encoding="utf-8")

    print(f"Wrote {json_path}")
    print(f"Wrote {tex_path}")
    print(to_latex_table(rows))


if __name__ == "__main__":
    main()
