"""Block graph powers and finite-block Slepian-Wolf coding demo."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from network_functional_compression import (
    build_all_characteristic_graphs,
    build_color_slepian_wolf_code,
    build_functional_codec,
    build_slepian_wolf_code,
    exact_slepian_wolf_error_rate,
    graph_power,
    minimum_entropy_coloring,
)
from network_functional_compression.probability import single_source_marginal


def parity(x1: int, x2: int) -> int:
    return (x1 + x2) % 2


def demo_graph_power_and_functional_colors() -> None:
    joint_pmf = {(x1, x2): 1.0 / 8.0 for x1 in [0, 1, 2, 3] for x2 in [0, 1]}
    graphs = build_all_characteristic_graphs(joint_pmf, parity)

    print("=== Blocklength graph power ===")
    powered = graph_power(graphs[0], blocklength=2)
    print(f"G_X1: |V|={len(graphs[0].vertices)}, |E|={len(graphs[0].edges())}")
    print(f"G_X1^2: |V|={len(powered.vertices)}, |E|={len(powered.edges())}")

    colorings = []
    for idx, graph in enumerate(graphs):
        marginal = single_source_marginal(joint_pmf, idx)
        result = minimum_entropy_coloring(graph, marginal)
        colorings.append(result.coloring)
        print(f"X{idx + 1} color map: {result.coloring}, H={result.entropy_bits:.4f}")

    codec = build_functional_codec(joint_pmf, colorings, parity)
    sw_code = build_color_slepian_wolf_code(
        joint_pmf,
        colorings,
        blocklength=2,
        bin_counts=(4, 4),
        binning="balanced",
    )

    source_blocks = ((0, 1), (1, 0))
    color_blocks = codec.encode_sequence(source_blocks)
    bins = sw_code.encode(color_blocks)
    decoded_colors = sw_code.decode(bins)
    function_values = codec.decode_sequence(decoded_colors)

    print("\n=== Functional color blocks through Slepian-Wolf bins ===")
    print(f"source blocks: {source_blocks}")
    print(f"color blocks: {color_blocks}")
    print(f"transmitted bins: {bins}")
    print(f"decoded colors: {decoded_colors}")
    print(f"decoded f block: {function_values}")


def demo_correlated_slepian_wolf() -> None:
    print("\n=== Correlated-source Slepian-Wolf compression ===")
    joint_pmf = {(0, 0): 0.5, (1, 1): 0.5}
    code = build_slepian_wolf_code(
        joint_pmf,
        blocklength=3,
        bin_counts=(1, 8),
        binning="balanced",
    )
    source_blocks = ((0, 1, 0), (0, 1, 0))
    bins = code.encode(source_blocks)
    decoded = code.decode(bins)
    print(f"rates bits/source-symbol: {code.rates_bits_per_symbol}")
    print(f"source blocks: {source_blocks}")
    print(f"transmitted bins: {bins}")
    print(f"decoded blocks: {decoded}")
    print(f"exact decoding error: {exact_slepian_wolf_error_rate(code):.6f}")


def main() -> None:
    demo_graph_power_and_functional_colors()
    demo_correlated_slepian_wolf()


if __name__ == "__main__":
    main()
