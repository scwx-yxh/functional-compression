"""Functional compression workflow matching the whiteboard formulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from source tree without installing the package.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from network_functional_compression import (
    PolynomialTerm,
    build_all_characteristic_graphs,
    build_color_partitions,
    build_functional_codec,
    check_coloring_connectivity_condition,
    exact_error_rate,
    linear_mod_q,
    minimum_entropy_coloring,
    polynomial_mod_q,
    product_mod_q,
    theorem33_rate_constraints,
    uniform_independent_joint_pmf,
)
from network_functional_compression.probability import single_source_marginal


def _format_subset(subset: tuple[int, ...]) -> str:
    return "{" + ",".join(str(index + 1) for index in subset) + "}"


def _run_workflow(
    title: str,
    joint_pmf: dict[tuple[int, ...], float],
    func,
    sample_count: int,
) -> None:
    print(f"\n=== {title} ===")

    # 1) produce graph
    print("Step 1) Produce graph G_Xi")
    graphs = build_all_characteristic_graphs(joint_pmf, func)
    for idx, graph in enumerate(graphs, start=1):
        print(f"  G_X{idx}: |V|={len(graph.vertices)}, |E|={len(graph.edges())}")

    # 2) color the graph
    print("Step 2) Color the graph")
    colorings = []
    for idx, graph in enumerate(graphs, start=1):
        marginal = single_source_marginal(joint_pmf, idx - 1)
        result = minimum_entropy_coloring(graph, marginal, exact_max_vertices=12)
        colorings.append(dict(result.coloring))
        print(
            f"  C(G_X{idx}): method={result.method}, "
            f"H(C_X{idx})={result.entropy_bits:.4f}, map={result.coloring}"
        )

    partitions = build_color_partitions(colorings)
    print("  Color classes:")
    for idx, classes in enumerate(partitions, start=1):
        print(f"    X{idx}: {classes}")

    # 3) send colors
    points = sorted([point for point, p in joint_pmf.items() if p > 0.0])
    sent = []
    print("Step 3) Send colors")
    for point in points[:sample_count]:
        color_tuple = tuple(colorings[i][point[i]] for i in range(len(colorings)))
        sent.append((point, color_tuple))
        print(f"  source point {point} -> sent colors {color_tuple}")

    # 4) receiver collects colors
    print("Step 4) Receiver collects colors")
    collected = []
    seen = set()
    for _, color_tuple in sent:
        if color_tuple in seen:
            continue
        seen.add(color_tuple)
        collected.append(color_tuple)
    print(f"  collected unique color tuples: {collected}")

    ccc_report = check_coloring_connectivity_condition(joint_pmf, colorings, func)
    print(f"  C.C.C. status: {'PASS' if ccc_report.satisfies_ccc else 'FAIL'}")

    # 5) inference the function used
    print("Step 5) Inference the function used")
    if ccc_report.satisfies_ccc:
        codec = build_functional_codec(joint_pmf, colorings, func, enforce_ccc=True)
        infer = codec.inference_function(strict=True)
        for point, color_tuple in sent:
            f_hat = infer(color_tuple)
            print(f"  infer g{color_tuple} = {f_hat} (true f={func(*point)})")
        error = exact_error_rate(joint_pmf, codec, func)
        print(f"  exact support error: {error:.6f}")
    else:
        print("  inference undefined: C.C.C. failed")

    constraints = theorem33_rate_constraints(joint_pmf, colorings)
    print("Rate constraints: sum_{i in S} R_i >= H(C_S | C_Sc)")
    for subset in sorted(constraints.keys(), key=lambda s: (len(s), s)):
        print(f"  S={_format_subset(subset)} -> {constraints[subset]:.4f}")


def _parse_int_list(raw: str, label: str) -> list[int]:
    parts = [chunk.strip() for chunk in raw.split(",") if chunk.strip()]
    if not parts:
        raise ValueError(f"{label} cannot be empty.")
    return [int(part) for part in parts]


def _parse_poly_terms(raw: str) -> list[PolynomialTerm]:
    """Parse terms like:
    - 2:1,3;4:2,4 (implicit power=1),
    - 2:1^2,3^1;4:2^3,4^2 (explicit powers),
    - 1,3;2,4 (coefficient omitted, default=1),
    using 1-based source indices.
    """
    terms = []
    chunks = [chunk.strip() for chunk in raw.split(";") if chunk.strip()]
    if not chunks:
        raise ValueError("terms cannot be empty for polynomial mode.")
    for chunk in chunks:
        coefficient = 1
        support_raw = chunk
        if ":" in chunk:
            coeff_raw, support_raw = chunk.split(":", 1)
            coefficient = int(coeff_raw.strip())
        support = []
        powers = []
        for token in (value.strip() for value in support_raw.split(",") if value.strip()):
            if "^" in token:
                index_raw, power_raw = token.split("^", 1)
                index = int(index_raw.strip()) - 1
                power = int(power_raw.strip())
            else:
                index = int(token) - 1
                power = 1
            support.append(index)
            powers.append(power)

        if not support:
            raise ValueError(f"Invalid support in term '{chunk}'.")
        terms.append(
            PolynomialTerm(
                coefficient=coefficient,
                support=tuple(support),
                powers=tuple(powers),
            )
        )
    return terms


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Whiteboard functional compression over F_q.",
    )
    parser.add_argument("--q", type=int, default=5, help="Finite field modulus q.")
    parser.add_argument("--m", type=int, default=4, help="Number of sources M.")
    parser.add_argument(
        "--jmax",
        type=int,
        default=None,
        help="Optional number of polynomial terms. If set, it must match parsed terms.",
    )
    parser.add_argument(
        "--mode",
        choices=["all", "linear", "product", "polynomial"],
        default="all",
        help="Which function family to run.",
    )
    parser.add_argument(
        "--alphas",
        default="1,2,3,4",
        help=(
            "Coefficients list. In linear mode: alpha_i per source (length M). "
            "In polynomial mode: optional alpha_j per term (length Jmax)."
        ),
    )
    parser.add_argument(
        "--betas",
        default="1,2,1,3",
        help=(
            "Scaling list. In product mode: beta_i per source (length M). "
            "In polynomial mode: either beta_i per source (length M) or "
            "beta_j per term (length Jmax)."
        ),
    )
    parser.add_argument(
        "--terms",
        default="2:1,3;4:2,4;1:1,2,3",
        help=(
            "Polynomial terms as coefficient:support list (1-based), separated by ';'. "
            "Use optional powers with '^', e.g. 2:1^2,3^4;1:2."
        ),
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=6,
        help="How many support samples to show in send/receive/inference steps.",
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()

    # Whiteboard setup: M independent uniform sources over F_q.
    q = args.q
    m = args.m
    joint_pmf = uniform_independent_joint_pmf(num_sources=m, q=q)

    alphas = _parse_int_list(args.alphas, "alphas")
    betas = _parse_int_list(args.betas, "betas")
    poly_terms = _parse_poly_terms(args.terms)
    jmax = len(poly_terms)
    if args.jmax is not None and args.jmax != jmax:
        raise ValueError(
            f"Provided jmax={args.jmax}, but parsed {jmax} polynomial terms."
        )

    titles = {"linear": "Linear Function", "product": "Product Function", "polynomial": "Polynomial Function"}
    modes = [args.mode] if args.mode != "all" else ["linear", "product", "polynomial"]
    for mode in modes:
        if mode == "linear":
            if len(alphas) != m:
                raise ValueError(
                    f"Linear mode expects {m} alpha values (got {len(alphas)})."
                )
            func = linear_mod_q(alphas=alphas, q=q)
        elif mode == "product":
            if len(betas) != m:
                raise ValueError(
                    f"Product mode expects {m} beta values (got {len(betas)})."
                )
            func = product_mod_q(betas=betas, q=q)
        else:
            poly_alphas = alphas if len(alphas) == jmax else None
            func = polynomial_mod_q(
                num_sources=m,
                q=q,
                terms=poly_terms,
                betas=betas,
                alphas=poly_alphas,
            )
        _run_workflow(
            title=titles[mode],
            joint_pmf=joint_pmf,
            func=func,
            sample_count=args.samples,
        )


if __name__ == "__main__":
    main()
