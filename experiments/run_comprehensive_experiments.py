"""Comprehensive experiments for the paper tables."""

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
    build_characteristic_graph,
    build_slepian_wolf_code,
    color_graph_power,
    exact_slepian_wolf_error_rate,
    linear_mod_q,
    polynomial_mod_q,
    product_mod_q,
    run_functional_compression,
    uniform_independent_joint_pmf,
)
from network_functional_compression.probability import entropy, single_source_marginal


@dataclass(frozen=True)
class FunctionalCase:
    name: str
    family: str
    q: int
    m: int
    joint_pmf_builder: Callable[[], Mapping[Tuple[int, ...], float]]
    func_builder: Callable[[], Callable[..., int]]
    note: str


def independent_joint_pmf(source_pmfs: Sequence[Sequence[float]]) -> Dict[Tuple[int, ...], float]:
    alphabets = [range(len(pmf)) for pmf in source_pmfs]
    joint: Dict[Tuple[int, ...], float] = {}
    for point in product(*alphabets):
        mass = 1.0
        for idx, value in enumerate(point):
            mass *= float(source_pmfs[idx][value])
        joint[point] = mass
    return joint


def diagonal_joint_pmf(q: int) -> Dict[Tuple[int, int], float]:
    return {(x, x): 1.0 / q for x in range(q)}


def subset_square_polynomial(num_sources: int, q: int, active_sources: int) -> Callable[..., int]:
    terms = [
        PolynomialTerm(coefficient=idx + 1, support=(idx,), powers=(2,))
        for idx in range(active_sources)
    ]
    return polynomial_mod_q(num_sources=num_sources, q=q, terms=terms)


def active_linear(num_sources: int, q: int, active_sources: int) -> Callable[..., int]:
    alphas = [(idx + 1) if idx < active_sources else 0 for idx in range(num_sources)]
    return linear_mod_q(alphas, q=q)


def positive_support_size(joint_pmf: Mapping[Tuple[int, ...], float]) -> int:
    return sum(1 for p in joint_pmf.values() if p > 0.0)


def color_count_vector(run) -> str:
    counts = [len(set(coloring.values())) for coloring in run.colorings]
    return "/".join(str(count) for count in counts)


def edge_vector(run) -> str:
    return "/".join(str(len(graph.edges())) for graph in run.source_graphs)


def run_functional_case(case: FunctionalCase) -> Dict:
    joint_pmf = dict(case.joint_pmf_builder())
    run = run_functional_compression(joint_pmf=joint_pmf, func=case.func_builder())
    all_sources = tuple(range(case.m))
    source_entropy = entropy(joint_pmf)
    color_entropy = run.rate_constraints[all_sources]
    valid = run.ccc_report.satisfies_ccc and run.error_rate == 0.0
    return {
        "name": case.name,
        "family": case.family,
        "q": case.q,
        "m": case.m,
        "support_size": positive_support_size(joint_pmf),
        "status": "valid" if valid else "ccc-fail",
        "source_entropy_bits": round(source_entropy, 4),
        "color_entropy_bits": round(color_entropy, 4),
        "ratio": round(color_entropy / source_entropy, 4) if source_entropy > 0 else math.nan,
        "color_counts": color_count_vector(run),
        "edges": edge_vector(run),
        "note": case.note,
    }


def square_func(*values: int) -> int:
    if len(values) != 1:
        raise ValueError("square_func expects one value.")
    return (values[0] * values[0]) % 5


def run_graph_power_cases() -> Sequence[Dict]:
    square_pmf = {(x,): 1.0 / 5.0 for x in range(5)}
    square_graph = build_characteristic_graph(square_pmf, 0, square_func)
    square_marginal = single_source_marginal(square_pmf, 0)

    def parity_func(x: int) -> int:
        return x % 2

    parity_pmf = {(x,): 1.0 / 4.0 for x in range(4)}
    parity_graph = build_characteristic_graph(parity_pmf, 0, parity_func)
    parity_marginal = single_source_marginal(parity_pmf, 0)

    rows = []
    for label, graph, marginal in [
        ("parity classes over four symbols", parity_graph, parity_marginal),
        ("square residues over five symbols", square_graph, square_marginal),
    ]:
        for blocklength in [1, 2, 3]:
            result = color_graph_power(
                graph,
                marginal,
                blocklength=blocklength,
                exact_max_vertices=30,
                random_restarts=32,
                seed=7,
            )
            rows.append(
                {
                    "case": label,
                    "n": blocklength,
                    "vertices": len(result.graph.vertices),
                    "edges": len(result.graph.edges()),
                    "method": result.coloring_result.method,
                    "entropy_bits": round(result.coloring_result.entropy_bits, 4),
                    "entropy_rate_bits": round(result.entropy_rate_bits, 4),
                }
            )
    return rows


def correlated_binary_pmf(crossover: float = 0.10) -> Dict[Tuple[int, int], float]:
    p_same = (1.0 - crossover) / 2.0
    p_diff = crossover / 2.0
    return {
        (0, 0): p_same,
        (1, 1): p_same,
        (0, 1): p_diff,
        (1, 0): p_diff,
    }


def run_slepian_wolf_cases() -> Sequence[Dict]:
    joint_pmf = correlated_binary_pmf(0.10)
    joint_entropy = entropy(joint_pmf)
    blocklength = 4
    settings = [
        (1, 16),
        (2, 16),
        (4, 4),
        (4, 16),
        (8, 8),
        (8, 16),
        (16, 16),
    ]
    rows = []
    for bin_counts in settings:
        code = build_slepian_wolf_code(
            joint_pmf,
            blocklength=blocklength,
            bin_counts=bin_counts,
            binning="balanced",
        )
        rates = code.rates_bits_per_symbol
        rows.append(
            {
                "n": blocklength,
                "bin_counts": f"{bin_counts[0]}/{bin_counts[1]}",
                "r1": round(rates[0], 4),
                "r2": round(rates[1], 4),
                "sum_rate": round(sum(rates), 4),
                "joint_entropy": round(joint_entropy, 4),
                "error_rate": round(exact_slepian_wolf_error_rate(code), 4),
            }
        )
    return rows


def latex_escape(value: object) -> str:
    text = str(value)
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("%", "\\%")
        .replace("&", "\\&")
    )


def functional_table(rows: Sequence[Dict]) -> str:
    lines = [
        "\\begin{tabular}{lllrrrrrrl}\n",
        "\\toprule\n",
        "Case & Family & Status & $q$ & $M$ & $|\\mathrm{supp}|$ & $H(X)$ & $H(C)$ & Ratio & Colors \\\\\n",
        "\\midrule\n",
    ]
    for row in rows:
        color_entropy = f"{row['color_entropy_bits']:.4f}" if row["status"] == "valid" else "--"
        ratio = f"{row['ratio']:.4f}" if row["status"] == "valid" else "--"
        lines.append(
            f"{latex_escape(row['name'])} & {latex_escape(row['family'])} & {latex_escape(row['status'])} & "
            f"{row['q']} & {row['m']} & "
            f"{row['support_size']} & {row['source_entropy_bits']:.4f} & "
            f"{color_entropy} & {ratio} & "
            f"{latex_escape(row['color_counts'])} \\\\\n"
        )
    lines.extend(["\\bottomrule\n", "\\end{tabular}\n"])
    return "".join(lines)


def graph_power_table(rows: Sequence[Dict]) -> str:
    lines = [
        "\\begin{tabular}{lrrrrr}\n",
        "\\toprule\n",
        "Base graph & $n$ & $|V(G^n)|$ & $|E(G^n)|$ & $H(\\chi(G^n))$ & Entropy rate \\\\\n",
        "\\midrule\n",
    ]
    for row in rows:
        lines.append(
            f"{latex_escape(row['case'])} & {row['n']} & {row['vertices']} & {row['edges']} & "
            f"{row['entropy_bits']:.4f} & {row['entropy_rate_bits']:.4f} \\\\\n"
        )
    lines.extend(["\\bottomrule\n", "\\end{tabular}\n"])
    return "".join(lines)


def sw_table(rows: Sequence[Dict]) -> str:
    lines = [
        "\\begin{tabular}{rrrrrr}\n",
        "\\toprule\n",
        "$B_1/B_2$ & $R_1$ & $R_2$ & $R_1+R_2$ & $H(X_1,X_2)$ & Error \\\\\n",
        "\\midrule\n",
    ]
    for row in rows:
        lines.append(
            f"{latex_escape(row['bin_counts'])} & {row['r1']:.4f} & {row['r2']:.4f} & "
            f"{row['sum_rate']:.4f} & {row['joint_entropy']:.4f} & {row['error_rate']:.4f} \\\\\n"
        )
    lines.extend(["\\bottomrule\n", "\\end{tabular}\n"])
    return "".join(lines)


def main() -> None:
    skew5 = [0.60, 0.10, 0.10, 0.10, 0.10]
    functional_cases = [
        FunctionalCase(
            "dense linear q3",
            "dense",
            3,
            3,
            lambda: uniform_independent_joint_pmf(3, 3),
            lambda: linear_mod_q([1, 1, 2], q=3),
            "Small dense baseline.",
        ),
        FunctionalCase(
            "dense linear q5",
            "dense",
            5,
            4,
            lambda: uniform_independent_joint_pmf(4, 5),
            lambda: linear_mod_q([1, 2, 3, 4], q=5),
            "All sources active.",
        ),
        FunctionalCase(
            "dense product q7",
            "dense",
            7,
            3,
            lambda: uniform_independent_joint_pmf(3, 7),
            lambda: product_mod_q([2, 3, 5], q=7),
            "Larger field product.",
        ),
        FunctionalCase(
            "sparse linear 2 of 5",
            "sparse",
            5,
            5,
            lambda: uniform_independent_joint_pmf(5, 5),
            lambda: active_linear(5, 5, 2),
            "Three inactive sources.",
        ),
        FunctionalCase(
            "square 1 of 4",
            "symmetry",
            5,
            4,
            lambda: uniform_independent_joint_pmf(4, 5),
            lambda: subset_square_polynomial(4, 5, 1),
            "One active squared source.",
        ),
        FunctionalCase(
            "square 2 of 4",
            "symmetry",
            5,
            4,
            lambda: uniform_independent_joint_pmf(4, 5),
            lambda: subset_square_polynomial(4, 5, 2),
            "Two active squared sources.",
        ),
        FunctionalCase(
            "square 4 of 4",
            "symmetry",
            5,
            4,
            lambda: uniform_independent_joint_pmf(4, 5),
            lambda: subset_square_polynomial(4, 5, 4),
            "All sources active with sign merging.",
        ),
        FunctionalCase(
            "square q7",
            "symmetry",
            7,
            4,
            lambda: uniform_independent_joint_pmf(4, 7),
            lambda: subset_square_polynomial(4, 7, 4),
            "Four square-residue color classes per source.",
        ),
        FunctionalCase(
            "square skewed",
            "nonuniform",
            5,
            4,
            lambda: independent_joint_pmf([skew5, skew5, skew5, skew5]),
            lambda: subset_square_polynomial(4, 5, 4),
            "Same graph as square 4 of 4 with skewed PMF.",
        ),
        FunctionalCase(
            "mixed powers",
            "polynomial",
            5,
            4,
            lambda: uniform_independent_joint_pmf(4, 5),
            lambda: polynomial_mod_q(
                num_sources=4,
                q=5,
                terms=[
                    PolynomialTerm(coefficient=1, support=(0, 2), powers=(2, 4)),
                    PolynomialTerm(coefficient=1, support=(1, 3), powers=(3, 2)),
                    PolynomialTerm(coefficient=1, support=(0, 1, 2), powers=(1, 2, 3)),
                ],
                alphas=[2, 4, 1],
                betas=[3, 2, 4],
            ),
            "Nonlinear term structure from the whiteboard model.",
        ),
        FunctionalCase(
            "correlated diagonal",
            "ccc check",
            5,
            2,
            lambda: diagonal_joint_pmf(5),
            lambda: (lambda x1, x2: x1),
            "Disconnected joint color class is rejected.",
        ),
    ]

    functional_rows = [run_functional_case(case) for case in functional_cases]
    graph_rows = list(run_graph_power_cases())
    sw_rows = list(run_slepian_wolf_cases())

    out_dir = Path(__file__).resolve().parent
    outputs = {
        "functional": functional_rows,
        "graph_power": graph_rows,
        "slepian_wolf": sw_rows,
    }
    (out_dir / "comprehensive_experiment_results.json").write_text(
        json.dumps(outputs, indent=2),
        encoding="utf-8",
    )
    (out_dir / "comprehensive_functional_table.tex").write_text(
        functional_table(functional_rows),
        encoding="utf-8",
    )
    (out_dir / "comprehensive_graph_power_table.tex").write_text(
        graph_power_table(graph_rows),
        encoding="utf-8",
    )
    (out_dir / "comprehensive_slepian_wolf_table.tex").write_text(
        sw_table(sw_rows),
        encoding="utf-8",
    )

    print(functional_table(functional_rows))
    print()
    print(graph_power_table(graph_rows))
    print()
    print(sw_table(sw_rows))


if __name__ == "__main__":
    main()
