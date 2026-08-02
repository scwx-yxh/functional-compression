# Presentation Cue Sheet

## 1. Opening
- Compute the function, not every source.
- 9/9 tests, zero error on valid cases, best case retains 16.4%.
- Preview: mechanism, implementation, evidence, limitations.

## 2. Motivation
- Classical parity: `f=(X1+X2) mod 2`.
- `X1 in {0,1,2,3}`; binary `X2`.
- Full recovery: 3 bits.
- Colors: `{0,2}/{1,3}` for X1 and `{0}/{1}` for X2.
- Sum-rate bound: 2 bits, 33.3% less, zero error.

## 3. Characteristic Graph
- Vertex = source symbol.
- Edge = must distinguish under a common supported context.
- F_5 square classes: {0}, {1,4}, {2,3}.
- Five symbols become three colors.

## 4. Pipeline
- Model -> graphs -> coloring -> C.C.C. -> bins -> decoder.
- Correctness contract: same colors must imply same function value.

## 5. Implementation
- Exact coloring for small graphs, MIS heuristic for larger graphs.
- Separate C.C.C., codec, rate, graph-power, and Slepian-Wolf modules.
- Pipeline returns inspectable intermediate results.

## 6. Results
- Dense functions: ratio 1.0.
- Sparse 2-of-5: ratio 0.4.
- One active square: ratio 0.1639.
- Structure and symmetry determine savings.

## 7. Square Case
- 1 and 4 merge; 2 and 3 merge.
- Three inactive sources collapse.
- 9.2877 -> 1.5219 bits.

## 8. Correctness
- Same color pair, different function outputs.
- C.C.C. rejects ambiguity.
- 9 tests pass; deliberate failure detected.

## 9. Graph Powers
- Vertices: 5, 25, 125.
- Edges: 8, 272, 7,448.
- Entropy rate stays 1.5219.
- Exact construction does not scale.

## 10. Slepian-Wolf
- n=4 means 16 possible blocks per source.
- Encoder sends a bin index, not the whole block.
- ML decoder searches compatible block pairs.
- Collisions create exact block error.
- Same sum rate 1.5: 4/16 bins gives 0.19 error; 8/8 bins gives 0.55.

## 11. Close
- Theory made executable and reproducible.
- Next: epsilon colorings, scalable codes, larger networks.
- Final line: transmit only the distinctions the function needs.
