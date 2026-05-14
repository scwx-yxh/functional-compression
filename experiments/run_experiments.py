"""Run multiple functional-compression experiments and export summaries."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Sequence, Tuple

from network_functional_compression import (
    PolynomialTerm,
    check_coloring_connectivity_condition,
    linear_mod_q,
    polynomial_mod_q,
    product_mod_q,
    run_functional_compression,
    uniform_independent_joint_pmf,
)


@dataclass(frozen=True)
class ExperimentCase:
    name: str
    q: int
    m: int
    func_builder: Callable[[], Callable[..., int]]
    note: str


def _support_size(joint_pmf: Mapping[Tuple[int, ...], float]) -> int:
    return sum(1 for p in joint_pmf.values() if p > 0.0)


def _entropy_vector(run) -> List[float]:
    return [round(result.entropy_bits, 4) for result in run.coloring_results]


def _edges_vector(run) -> List[int]:
    return [len(graph.edges()) for graph in run.source_graphs]


def _all_subset(run) -> Tuple[int, ...]:
    return tuple(range(len(run.source_graphs)))


def _normalize_coloring_map(coloring: Mapping[int, int]) -> Dict[int, int]:
    return {int(symbol): int(coloring[symbol]) for symbol in sorted(coloring.keys())}


def _source_maps_to_inline(source_maps: Sequence[Mapping[int, int]]) -> str:
    parts = []
    for idx, mapping in enumerate(source_maps, start=1):
        lhs = ",".join(f"{symbol}->{color}" for symbol, color in mapping.items())
        parts.append(f"X{idx}:{lhs}")
    return "; ".join(parts)


def run_pipeline_case(case: ExperimentCase) -> Dict:
    joint_pmf = uniform_independent_joint_pmf(num_sources=case.m, q=case.q)
    run = run_functional_compression(joint_pmf=joint_pmf, func=case.func_builder())
    all_subset = _all_subset(run)
    source_color_maps = [_normalize_coloring_map(c) for c in run.colorings]
    return {
        "name": case.name,
        "q": case.q,
        "m": case.m,
        "support_size": _support_size(joint_pmf),
        "ccc": run.ccc_report.satisfies_ccc,
        "error_rate": run.error_rate,
        "color_entropy_bits": _entropy_vector(run),
        "edges_per_graph": _edges_vector(run),
        "source_color_maps": source_color_maps,
        "sum_rate_lower_bound_bits": round(run.rate_constraints[all_subset], 4),
        "note": case.note,
    }


def run_ccc_failure_case() -> Dict:
    def target(x1: int, x2: int) -> int:
        return 0 if (x1, x2) == (0, 0) else 1

    joint_pmf = {(0, 0): 0.5, (0, 1): 0.0, (1, 0): 0.0, (1, 1): 0.5}
    colorings = ({0: 0, 1: 0}, {0: 0, 1: 0})
    report = check_coloring_connectivity_condition(joint_pmf, colorings, target)
    return {
        "name": "E8_ccc_failure_manual",
        "q": 2,
        "m": 2,
        "support_size": _support_size(joint_pmf),
        "ccc": report.satisfies_ccc,
        "error_rate": None,
        "color_entropy_bits": [0.0, 0.0],
        "edges_per_graph": [0, 0],
        "source_color_maps": [{0: 0, 1: 0}, {0: 0, 1: 0}],
        "sum_rate_lower_bound_bits": None,
        "note": "Deliberate disconnected-class ambiguity case.",
    }


def to_markdown_table(rows: Sequence[Dict]) -> str:
    header = (
        "| ID | q | M | |support| | C.C.C. | Error | H(C_Xi) bits | "
        "|E(G_Xi)| | Source Color Maps | Sum-rate LB (bits) | Note |\n"
    )
    sep = "|---|---:|---:|---:|:---:|---:|---|---|---|---:|---|\n"
    lines = [header, sep]
    for row in rows:
        err = "n/a" if row["error_rate"] is None else f"{row['error_rate']:.6f}"
        hvec = ", ".join(f"{value:.4f}" for value in row["color_entropy_bits"])
        evec = ", ".join(str(value) for value in row["edges_per_graph"])
        source_maps = _source_maps_to_inline(row["source_color_maps"])
        sum_lb = (
            "n/a"
            if row["sum_rate_lower_bound_bits"] is None
            else f"{row['sum_rate_lower_bound_bits']:.4f}"
        )
        lines.append(
            f"| {row['name']} | {row['q']} | {row['m']} | {row['support_size']} | "
            f"{'PASS' if row['ccc'] else 'FAIL'} | {err} | {hvec} | {evec} | {source_maps} | {sum_lb} | "
            f"{row['note']} |\n"
        )
    return "".join(lines)


def main() -> None:
    cases = [
        ExperimentCase(
            name="E1_linear_q5_m4",
            q=5,
            m=4,
            func_builder=lambda: linear_mod_q([1, 2, 3, 4], q=5),
            note="Baseline dense linear objective.",
        ),
        ExperimentCase(
            name="E2_product_q5_m4",
            q=5,
            m=4,
            func_builder=lambda: product_mod_q([1, 2, 1, 3], q=5),
            note="Dense multiplicative objective.",
        ),
        ExperimentCase(
            name="E3_poly_source_beta_q5_m4",
            q=5,
            m=4,
            func_builder=lambda: polynomial_mod_q(
                num_sources=4,
                q=5,
                terms=[
                    PolynomialTerm(coefficient=2, support=(0, 2)),
                    PolynomialTerm(coefficient=4, support=(1, 3)),
                    PolynomialTerm(coefficient=1, support=(0, 1, 2)),
                ],
                betas=[1, 2, 1, 3],
            ),
            note="Polynomial with source-level betas (len=M).",
        ),
        ExperimentCase(
            name="E4_poly_jmax_beta_power_q5_m4",
            q=5,
            m=4,
            func_builder=lambda: polynomial_mod_q(
                num_sources=4,
                q=5,
                terms=[
                    PolynomialTerm(coefficient=1, support=(0, 2), powers=(2, 4)),
                    PolynomialTerm(coefficient=1, support=(1, 3), powers=(3, 2)),
                    PolynomialTerm(coefficient=1, support=(0, 1, 2), powers=(1, 2, 3)),
                ],
                alphas=[2, 4, 1],
                betas=[3, 2, 4],  # term-level (len=Jmax)
            ),
            note="Polynomial with term-level betas and nontrivial powers.",
        ),
        ExperimentCase(
            name="E5_poly_sparse_subset_q5_m4",
            q=5,
            m=4,
            func_builder=lambda: polynomial_mod_q(
                num_sources=4,
                q=5,
                terms=[
                    PolynomialTerm(coefficient=3, support=(0,)),
                    PolynomialTerm(coefficient=1, support=(1,), powers=(2,)),
                ],
                betas=[1, 1, 1, 1],
            ),
            note="Sparse polynomial uses only X1,X2; X3,X4 expected compressible.",
        ),
        ExperimentCase(
            name="E6_linear_q3_m3",
            q=3,
            m=3,
            func_builder=lambda: linear_mod_q([1, 1, 2], q=3),
            note="Smaller field baseline.",
        ),
        ExperimentCase(
            name="E7_product_q7_m3",
            q=7,
            m=3,
            func_builder=lambda: product_mod_q([2, 3, 5], q=7),
            note="Larger field baseline.",
        ),
    ]

    results = [run_pipeline_case(case) for case in cases]
    results.append(run_ccc_failure_case())

    out_dir = Path(__file__).resolve().parent
    json_path = out_dir / "experiment_results.json"
    md_path = out_dir / "experiment_results.md"

    with json_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    table = to_markdown_table(results)
    md_content = "# Experiment Results\n\n" + table
    with md_path.open("w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    print()
    print(table)


if __name__ == "__main__":
    main()
