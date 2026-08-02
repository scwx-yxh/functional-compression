# Network Functional Compression - Speaker Script

Target length: approximately 10 minutes

## Slide 1 - Compute the function, not the sources

My semester project is a practical toolkit for network functional compression over finite alphabets.

The central idea is simple: in many distributed systems, the receiver does not need to reconstruct every source. It only needs a function of those sources. If we identify exactly which distinctions affect that function, we can avoid transmitting irrelevant information.

## Slide 2 - The classical modulo-2 example

This is the classical parity example used in the project.

The first source, X1, is uniform on zero, one, two, and three. The second source, X2, is binary. The receiver wants the modulo-two sum, f equals X1 plus X2 modulo two.

If the receiver reconstructs both original sources, the joint entropy is three bits: two bits for X1 and one bit for X2.

For computing parity, however, the exact value of X1 is unnecessary. The encoder only needs to report whether X1 is even or odd. Therefore zero merges with two, and one merges with three. X2 remains binary.

The resulting color variables require one bit each, so the practical sum-rate lower bound is two bits. This is a 33.3 percent reduction from full source recovery, while the desired modulo-two function is decoded with exactly zero support error.

## Slide 3 - Characteristic graphs identify necessary distinctions

The key object is the characteristic graph for each source.

Each vertex is a possible source symbol. Two symbols are connected by an edge if there is a common context for the other sources in which those symbols produce different function values. An edge therefore means that the symbols must remain distinguishable.

This slide shows the square-residue function over F_5. The five symbols map into only three functionally distinct classes: zero by itself, one and four together, and two and three together.

A valid coloring assigns the same color to symbols that are not connected. Here, five source symbols become three colors, with an entropy of 1.5219 bits for the active source.

The graph converts a functional-compression question into a concrete graph-coloring problem.

## Slide 4 - End-to-end architecture

The implementation follows a six-stage pipeline.

First, it accepts a joint probability distribution and a target function. Second, it constructs one characteristic graph for each source. Third, it finds a low-entropy coloring using either an exact branch-and-bound solver or a maximum-independent-set heuristic.

Fourth, it checks the Coloring Connectivity Condition, or C.C.C. This verifies that every supported joint color tuple determines exactly one function value.

Fifth, this is an optional choice,color blocks may be compressed using finite-block Slepian-Wolf binning. Finally, the receiver decodes the color blocks and evaluates the desired function.

The contract at the bottom summarizes the correctness requirement: if two supported source tuples have the same color tuple, they must have the same function value.

## Slide 5 - Implementation structure

The code structure mirrors the mathematics rather than hiding it behind one black-box function.

The probability and finite-field modules define the source model and linear, product, or polynomial functions. The characteristic-graph module performs support-aware confusability analysis.

For coloring, small graphs use exact minimum-entropy branch-and-bound. Graphs above the configured threshold which is 12, use a repeated weighted independent-set heuristic, because minimum-entropy coloring is NP-hard in general.

The C.C.C. module analyzes connected components inside joint color classes. The codec then builds a deterministic lookup decoder, while the rates module computes the conditional-entropy rate constraints.

The blocklength and Slepian-Wolf modules add explicit graph powers, distributed bins, and exact maximum-likelihood decoding for small finite supports.

The pipeline wrapper returns all intermediate objects, diagnostics, errors, and rates, so each result can be inspected and reproduced.

## Slide 6 - Function structure determines compression

This chart reports the retained entropy ratio, H of C divided by H of X. Lower values mean greater functional savings.

Dense linear functions retain a ratio of one. In those cases, every source symbol can change the function under some common context, so the characteristic graphs are complete and no merging is possible.

The mixed-power polynomial provides only a small gain, retaining about 91.4 percent.

The larger gains come from sparsity and symmetry. A sparse linear function using only two of five sources retains exactly 40 percent. Square functions merge symbols with the same residue, and the one-active-source square case retains only 16.4 percent.

The main conclusion is that alphabet size alone does not predict the compression gain. The important factors are which variables the function uses and which algebraic symmetries it contains.

Transition: The best result becomes especially clear when we inspect the square mapping directly.

## Slide 7 - Why the square function compresses

Over F_5, the input values are zero through four. After squaring modulo five, one and four both map to one, while two and three both map to four.

The coloring captures exactly these equivalence classes: zero, the pair one and four, and the pair two and three.

In this experiment, only the first of four sources appears in the target function. The three inactive sources each collapse to a constant color, while the active source requires only three colors.

As a result, the transmitted color entropy is 1.5219 bits instead of the full tuple entropy of 9.2877 bits.

This example demonstrates the two main sources of functional compression: irrelevant variables disappear, and algebraically equivalent values merge.

## Slide 8 - C.C.C. protects correctness

This is a deliberate failure case that explains why proper graph colorings are not sufficient by themselves.

Suppose the supported source tuples are only zero-zero and one-one. If both sources use one constant color, both tuples produce the same transmitted color pair, A-A.

However, the desired function value is zero for the first tuple and one for the second. The supported tuples are disconnected, so there is no path that enforces consistency between them.

The C.C.C. check detects this ambiguity and rejects the coloring before the codec is built.

The validation results on the right show that all nine automated tests pass, valid cases have zero support error, and the deliberate ambiguous case is correctly rejected.

Transition: After validating the single-letter pipeline, I added small blocklength experiments. It is experimental and it is not well performed.

## Slide 9 - Graph powers scale exponentially

For blocklength n, the implementation explicitly constructs the OR graph power G to the n.

In the square-residue example, the number of vertices grows from 5 to 25 to 125. The number of edges grows much faster, from 8 to 272 and then to 7,448.

The first two graph powers are colored exactly. At n equals three, the graph has 125 vertices, so the implementation switches to the MIS heuristic.

For this symmetric example, the entropy rate remains constant at 1.5219 bits per source symbol. This confirms the graph-power and coloring implementation, but it also demonstrates the scalability problem: explicit graph construction grows exponentially even when the information rate stays simple.

When it comes to practical use, it is not that useful.

## Slide 10 - Rate allocation matters at short blocklengths

This slide is about finite-block Slepian-Wolf coding, so the unit is no longer a single source symbol. The experiment uses correlated binary sources with blocklength four. That means each source produces a four-bit block, and each source has sixteen possible blocks.

The encoder does not send the whole block. It maps each four-bit block into a bin and sends only the bin index. The decoder receives one bin index from each encoder, enumerates the joint block pairs that are compatible with those two bins, and chooses the most likely pair using the known joint distribution.

The finite-block issue is collisions. If several plausible source-block pairs land in the same bin pair, the maximum-likelihood decoder may choose the wrong one.

Both configurations on this slide have the same total rate of 1.5 bits per source symbol, slightly above the joint entropy of 1.469 bits. The difference is how the bins are allocated.

With an asymmetric allocation of four bins for the first source and sixteen for the second, the exact block error is 0.19. With a symmetric allocation of eight bins for each source, the error rises to 0.55. That is about a 65 percent reduction in error at the same total rate.

The reason is that Slepian-Wolf coding is governed by subset constraints, not only by the total rate. At a short blocklength, balanced deterministic bins may leave more high-probability collisions than an allocation that preserves one source almost losslessly.

When both sources use all sixteen bins, the sum rate reaches two bits and the exact error becomes zero.

## Slide 11 - Conclusion and next steps

This project turns the characteristic-graph theory of network functional compression into an executable and inspectable toolkit.

It implements graph construction, entropy-aware coloring, C.C.C. verification, exact function decoding, rate constraints, explicit graph powers, and finite-block Slepian-Wolf experiments.

The experiments show that the method preserves exact function computation while exploiting sparse structure and algebraic symmetry. They also show where the current approach stops scaling.

The most important next steps are typical-set pruning and epsilon colorings for larger graph powers, scalable Slepian-Wolf codes such as LDPC or polar constructions, and extension from the current finite-source workflow to larger tree networks.

The main message is: distributed sources should transmit only the distinctions that the receiver's function actually needs.

Thank you. I am happy to take questions.

## Likely Questions

### Why not simply remove unused variables manually?

Unused variables are the simplest case. Characteristic graphs also detect less obvious equivalences, such as one and four producing the same square residue over F_5. The method derives these equivalences from the probability support and target function.

### Is the compression lossy?

For the valid finite-support experiments, the desired function is decoded with exactly zero support error. The sources themselves are not reconstructed, but the requested function is preserved.

### Is the coloring always optimal?

The exact branch-and-bound method is used for small graphs. Larger graphs use a heuristic, so global minimum entropy is not guaranteed in the general NP-hard case.

### Why is C.C.C. needed after proper coloring?

Proper coloring handles per-source confusability. C.C.C. handles joint support structure and prevents a shared color tuple from representing disconnected components with different function values.

### What is the largest limitation?

Explicit graph powers and exhaustive maximum-likelihood decoding grow exponentially. The current blocklength implementation is intended for validation and small experiments, not long industrial codes.
