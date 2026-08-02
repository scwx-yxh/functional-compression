# Network Functional Compression (Code Implementation)

This repository now contains a dependency-free Python implementation of key ideas from:

- Feizi and Medard, **"On Network Functional Compression"** (IEEE TIT, 2014 / arXiv:1011.5496).

The code focuses on finite-alphabet, one-stage practical workflows.

## What is implemented

1. Characteristic graph construction
- `build_characteristic_graph` and `build_all_characteristic_graphs`
- Implements the confusability definition (Definition 5/6 style): two source symbols are adjacent if they can lead to different function values under a common non-zero-probability context.

2. Minimum-entropy coloring
- `exact_min_entropy_coloring`: branch-and-bound exact solver for small graphs.
- `heuristic_mis_entropy_coloring`: repeated weighted independent-set extraction (Section VI-B3 style heuristic).
- `minimum_entropy_coloring`: automatic exact/heuristic selection by graph size.

3. Coloring Connectivity Condition (C.C.C.)
- `check_coloring_connectivity_condition`
- Builds joint coloring classes, checks support-grid connectivity, and verifies disconnected parts do not create function ambiguity.

4. Functional codec (coloring + lookup table)
- `build_functional_codec`
- `exact_error_rate`
- Produces deterministic encoders/decoder tables and validates ambiguity.

5. One-stage rate constraints
- `theorem33_rate_constraints`
- `two_source_rate_bounds`
- Computes practical single-letter inequalities of the form:
  - \(\sum_{i \in S} R_i \ge H(C_S \mid C_{S^c})\)
  where \(C_i\) is the color random variable for source \(i\).

6. Whiteboard finite-field workflow (`X_i in F_q`)
- `uniform_independent_joint_pmf`
- `linear_mod_q`, `product_mod_q`, `polynomial_mod_q`
- `run_functional_compression` (end-to-end: build `G_Xi`, color, check C.C.C., decode `f`)

7. Blocklength-n graph powers
- `graph_power`: builds the OR power \(G^n\) used in characteristic-graph coding.
- `iid_sequence_pmf` and `iid_block_joint_pmf`: build IID sequence/block PMFs.
- `make_block_function`: lifts a single-letter target function to length-\(n\) source blocks.
- `color_graph_power`: builds and colors \(G^n\), reporting entropy per source symbol.

8. Finite-blocklength Slepian-Wolf coding
- `build_slepian_wolf_code`: distributed binning encoders plus maximum-likelihood decoder.
- `build_color_slepian_wolf_code`: Slepian-Wolf code for color random variables induced by graph colorings.
- `exact_slepian_wolf_error_rate`: exact block error probability by finite support enumeration.
- `FunctionalCodec.encode_sequence` / `decode_sequence`: bridge graph-color blocks to decoded function blocks.

## Project layout

- `network_functional_compression/graph.py`: graph data structure
- `network_functional_compression/probability.py`: PMF helpers
- `network_functional_compression/characteristic_graph.py`
- `network_functional_compression/coloring.py`
- `network_functional_compression/ccc.py`
- `network_functional_compression/codec.py`
- `network_functional_compression/rates.py`
- `network_functional_compression/finite_field.py`
- `network_functional_compression/blocklength.py`
- `network_functional_compression/slepian_wolf.py`
- `network_functional_compression/pipeline.py`
- `examples/parity_demo.py`: parity example from the paper
- `examples/ccc_failure_demo.py`: explicit C.C.C. failure construction
- `examples/whiteboard_functional_compression.py`: linear/product/polynomial over `F_q`
- `examples/block_slepian_wolf_demo.py`: graph powers and finite-block Slepian-Wolf binning

## Quick start

Run the parity example:

```powershell
python examples/parity_demo.py
```

Run the C.C.C. failure example:

```powershell
python examples/ccc_failure_demo.py
```

Run the whiteboard finite-field workflow:

```powershell
python examples/whiteboard_functional_compression.py
```

Run the block graph-power and Slepian-Wolf demo:

```powershell
python examples/block_slepian_wolf_demo.py
```

Custom example (Command Prompt style):

```cmd
python examples\whiteboard_functional_compression.py --mode polynomial --q 5 --m 4 --betas 1,2,1,3 --terms 2:1,3;4:2,4;1:1,2,3
```

Polynomial mode parameter sizing:
- `Jmax = number of polynomial terms`.
- `alphas` can be length `Jmax` (term coefficients `alpha_j`).
- `betas` can be:
  - length `M` (source coefficients `beta_i`), or
  - length `Jmax` (term-scale coefficients `beta_j`).
- Optional `--jmax` enforces that parsed terms match your intended term count.

Polynomial terms support powers per variable:
- `2:1,3` means \(2 \cdot (\beta_1 x_1^1)(\beta_3 x_3^1)\)
- `2:1^2,3^4` means \(2 \cdot (\beta_1 x_1^2)(\beta_3 x_3^4)\)
- In `cmd.exe`, escape `^` as `^^` (example: `1^^2`).

Run tests:

```powershell
python -m pytest tests
```

## Notes and scope

- The main functional-compression pipeline remains a practical finite-alphabet, one-stage workflow; explicit small-block helpers are available for finite \(n\).
- Blocklength helpers now build explicit finite \(G_{X_i}^n\) graph powers and IID block PMFs. These are intended for small \(n\), since graph powers grow exponentially.
- The Slepian-Wolf layer is a finite-support binning + maximum-likelihood decoder. It is useful for experiments and exact small-block error calculations, but it is not an industrial-strength long-block code.
- Epsilon-colorings, typical-set pruning, and asymptotic \(n \to \infty\) code constructions remain future extensions.
- The provided heuristic follows the paper's stated intuition (MIS-driven class extraction) but does not guarantee global optimum (the minimum-entropy coloring problem is NP-hard in general).
