from network_functional_compression import (
    PolynomialTerm,
    build_all_characteristic_graphs,
    build_color_partitions,
    build_color_slepian_wolf_code,
    build_functional_codec,
    build_inference_function,
    build_slepian_wolf_code,
    check_coloring_connectivity_condition,
    exact_error_rate,
    exact_slepian_wolf_error_rate,
    graph_power,
    iid_block_joint_pmf,
    linear_mod_q,
    make_block_function,
    minimum_entropy_coloring,
    polynomial_mod_q,
    product_mod_q,
    run_functional_compression,
    two_source_rate_bounds,
    uniform_independent_joint_pmf,
)
from network_functional_compression.probability import single_source_marginal


def parity(x1, x2):
    return (x1 + x2) % 2


def test_parity_pipeline():
    joint_pmf = {(x1, x2): 1.0 / 8.0 for x1 in [0, 1, 2, 3] for x2 in [0, 1]}
    graphs = build_all_characteristic_graphs(joint_pmf, parity)

    colorings = []
    for idx, graph in enumerate(graphs):
        marginal = single_source_marginal(joint_pmf, idx)
        result = minimum_entropy_coloring(graph, marginal, exact_max_vertices=12)
        colorings.append(result.coloring)

    report = check_coloring_connectivity_condition(joint_pmf, colorings, parity)
    assert report.satisfies_ccc

    codec = build_functional_codec(joint_pmf, colorings, parity, enforce_ccc=True)
    assert exact_error_rate(joint_pmf, codec, parity) == 0.0

    bounds = two_source_rate_bounds(joint_pmf, colorings)
    assert bounds["R1_min"] >= 0.0
    assert bounds["R2_min"] >= 0.0
    assert bounds["R1_plus_R2_min"] >= max(bounds["R1_min"], bounds["R2_min"])


def test_ccc_failure_is_detected():
    def target(x1, x2):
        return 0 if (x1, x2) == (0, 0) else 1

    joint_pmf = {(0, 0): 0.5, (0, 1): 0.0, (1, 0): 0.0, (1, 1): 0.5}
    colorings = [{0: 0, 1: 0}, {0: 0, 1: 0}]

    report = check_coloring_connectivity_condition(joint_pmf, colorings, target)
    assert not report.satisfies_ccc


def test_mod_q_function_builders():
    linear = linear_mod_q([1, 2, 4], q=5)
    assert linear(3, 1, 4) == (1 * 3 + 2 * 1 + 4 * 4) % 5

    product = product_mod_q([2, 3, 1], q=5)
    assert product(3, 1, 4) == ((2 * 3) * (3 * 1) * (1 * 4)) % 5

    poly = polynomial_mod_q(
        num_sources=3,
        q=5,
        terms=[
            PolynomialTerm(coefficient=2, support=(0, 2)),
            PolynomialTerm(coefficient=1, support=(1,)),
        ],
        betas=[1, 3, 2],
    )
    expected = (2 * ((1 * 3) % 5) * ((2 * 4) % 5) + 1 * ((3 * 1) % 5)) % 5
    assert poly(3, 1, 4) == expected

    poly_with_powers = polynomial_mod_q(
        num_sources=3,
        q=5,
        terms=[
            PolynomialTerm(coefficient=2, support=(0, 2), powers=(2, 3)),
            PolynomialTerm(coefficient=1, support=(1,), powers=(4,)),
        ],
        betas=[1, 3, 2],
    )
    expected_with_powers = (
        2 * ((1 * pow(3, 2, 5)) % 5) * ((2 * pow(4, 3, 5)) % 5)
        + 1 * ((3 * pow(1, 4, 5)) % 5)
    ) % 5
    assert poly_with_powers(3, 1, 4) == expected_with_powers

    # Jmax-driven alphas and betas: lengths follow number of terms, not sources.
    poly_with_jmax_params = polynomial_mod_q(
        num_sources=3,
        q=5,
        terms=[
            PolynomialTerm(coefficient=99, support=(0, 2), powers=(2, 3)),  # overridden
            PolynomialTerm(coefficient=88, support=(1,), powers=(4,)),      # overridden
        ],
        alphas=[2, 1],
        betas=[3, 4],  # treated as term-scale betas (length Jmax)
    )
    expected_jmax = (
        (2 * 3) * (pow(3, 2, 5) * pow(4, 3, 5) % 5)
        + (1 * 4) * pow(1, 4, 5)
    ) % 5
    assert poly_with_jmax_params(3, 1, 4) == expected_jmax


def test_whiteboard_style_pipeline_runs():
    joint_pmf = uniform_independent_joint_pmf(num_sources=3, q=3)
    func = linear_mod_q([1, 1, 2], q=3)
    run = run_functional_compression(joint_pmf=joint_pmf, func=func)

    assert len(run.source_graphs) == 3
    assert len(run.colorings) == 3
    assert run.ccc_report.satisfies_ccc
    assert run.codec is not None
    assert run.error_rate == 0.0


def test_color_partitions_and_inference_function():
    joint_pmf = {(x1, x2): 1.0 / 8.0 for x1 in [0, 1, 2, 3] for x2 in [0, 1]}
    graphs = build_all_characteristic_graphs(joint_pmf, parity)
    colorings = []
    for idx, graph in enumerate(graphs):
        marginal = single_source_marginal(joint_pmf, idx)
        result = minimum_entropy_coloring(graph, marginal, exact_max_vertices=12)
        colorings.append(result.coloring)

    codec = build_functional_codec(joint_pmf, colorings, parity, enforce_ccc=True)
    partitions = build_color_partitions(colorings)
    assert len(partitions) == 2
    assert all(len(classes) >= 1 for classes in partitions)

    infer = build_inference_function(codec, strict=True)
    for point in joint_pmf.keys():
        colors = codec.encode(point)
        assert infer(colors) == parity(*point)

    infer_safe = codec.inference_function(strict=False, default=-1)
    assert infer_safe((99, 99)) == -1


def test_graph_power_uses_or_product_edges():
    graph = build_all_characteristic_graphs(
        {(x1, x2): 1.0 / 8.0 for x1 in [0, 1, 2, 3] for x2 in [0, 1]},
        parity,
    )[0]

    powered = graph_power(graph, blocklength=2)
    assert len(powered.vertices) == 16
    assert powered.has_edge((0, 0), (1, 0))
    assert powered.has_edge((0, 0), (0, 1))
    assert not powered.has_edge((0, 2), (2, 0))


def test_iid_block_joint_pmf_and_block_function():
    joint_pmf = {(0, 0): 0.5, (1, 1): 0.5}
    block_pmf = iid_block_joint_pmf(joint_pmf, blocklength=2)
    assert len(block_pmf) == 4
    assert block_pmf[((0, 1), (0, 1))] == 0.25

    block_parity = make_block_function(parity)
    assert block_parity((0, 1, 1), (1, 1, 0)) == (1, 0, 1)


def test_slepian_wolf_recovers_correlated_blocks():
    joint_pmf = {(0, 0): 0.5, (1, 1): 0.5}
    code = build_slepian_wolf_code(
        joint_pmf,
        blocklength=3,
        bin_counts=(1, 8),
        binning="balanced",
    )

    source_blocks = ((0, 1, 0), (0, 1, 0))
    bins = code.encode(source_blocks)
    assert bins[0] == 0
    assert code.decode(bins) == source_blocks
    assert code.rates_bits_per_symbol == (0.0, 1.0)
    assert exact_slepian_wolf_error_rate(code) == 0.0


def test_functional_codec_with_color_slepian_wolf_blocks():
    joint_pmf = {(x1, x2): 1.0 / 8.0 for x1 in [0, 1, 2, 3] for x2 in [0, 1]}
    graphs = build_all_characteristic_graphs(joint_pmf, parity)
    colorings = []
    for idx, graph in enumerate(graphs):
        marginal = single_source_marginal(joint_pmf, idx)
        colorings.append(minimum_entropy_coloring(graph, marginal).coloring)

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
    decoded_color_blocks = sw_code.decode(sw_code.encode(color_blocks))
    assert decoded_color_blocks == color_blocks
    assert codec.decode_sequence(decoded_color_blocks) == (1, 1)
