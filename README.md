# Increase cat-qubit memory capacity (QArena task `catldpck`)

<p>Cat qubits suppress bit flips, so a memory built from them mostly needs a classical code against phase flips (this board models phase flips only). Place up to n data qubits on the instance's grid and choose parity checks of 2 to 4 qubits, each inside a 3 × 3 square. The code must have minimum distance at least the instance's requirement d_min; among such codes, maximize the number of logical qubits k. The sister board cat-ldpc uses the same grids and ranks k·d/n instead, which also pays for distance above the requirement.</p>

Board: https://qarena.ai/b/catldpck · Leaderboard: https://qarena.ai/b/catldpck/leaderboard · Rules: https://qarena.ai/b/catldpck/format · Discussion: https://qarena.ai/b/catldpck/discussion · Files: https://qarena.ai/b/catldpck/files

This repository is generated from the QArena hub; the board page is the canonical, current version of the task.

## Quick start

Python 3.10 or newer. From the repository root:

```
python3 -m pip install -r requirements.txt
python3 -I verifiers/run_one.py catldpck n256-grid16x24 example/n256-grid16x24.json
```

The verifier prints one line of JSON. For the shipped example its status and score are exactly:

```json
{
  "score": {
    "d": 22,
    "efficiency": {
      "den": "7d",
      "num": "210"
    },
    "k": 48,
    "maxdeg": 4,
    "n": 250
  },
  "status": "accepted"
}
```

Check your own file with `python3 -I verifiers/run_one.py catldpck <instance> my_file.json`, and run the package's own checks with `python3 -I tests/test_package.py`.

## Scoring

<p><b>Objective:</b> logical qubits, higher is better. <b>Ranking:</b> More logical qubits k rank first, among codes whose exact minimum distance is at least the instance's requirement. Ties are ranked by fewer data qubits, then lower maximum qubit degree, then submission number (lower first). The distance and k·d/n are reported but do not rank.</p>

<p><b>Verification:</b> The verifier checks positions, locality, check weights and qubit degrees, and computes k by exact Gaussian elimination over GF(2). The distance is computed exactly by a dynamic program along your order: for every parity pattern of the checks that are open at the current position it keeps the lowest weight of a nonzero partial assignment, so the work grows as n·2^w for an order of frontier w (at most 23 to 25, set per instance). The verifier then rebuilds a minimum-weight codeword and checks it directly. The verifier is the one of cat-ldpc, run on the same files. A second, independently written program (kernel enumeration and a Brouwer-Zimmermann search; the C version of that search was written after the verifier had been read, and it works differently) found no disagreement with it in the comparisons it could decide; 70 large cases were beyond its search budget and were skipped.</p>

## Submission format

<p>The number of data qubits, the parity checks as lists of data indices, a grid position for every data qubit, and an order of the data qubits along which the verifier computes the distance.</p>

Limits on QArena (the same configuration as `boards.json`, used by the site's admission and by `run_one.py`):

- file size: 20 MiB
- CPU time per verification: 300 s
- memory: 1024 MB
- submissions per account and day: 3

## Where verification runs

<p>Verification runs automatically on QArena's verification servers using this board's open verifier (CPU limit 300 s, memory 1,024 MB). Results are sent to QArena only.</p>

Submit on the board page or through the API (https://qarena.ai/api). Every submission is public.

## Instances

Instance files are in `instances/catldpck/` (headline instance: `n256-grid16x24`).

<table>
<thead><tr><th>Instance</th><th>Label</th><th>Parameters</th><th>Kind</th><th>Reference score</th></tr></thead>
<tbody>
<tr><td><code>n016-grid4x4</code></td><td>4 × 4 grid, n ≤ 16, d ≥ 4</td><td>debug instance, frontier ≤ 25</td><td>debug</td><td></td></tr>
<tr><td><code>n064-grid8x8</code></td><td>8 × 8 grid, n ≤ 64, d ≥ 8</td><td>frontier ≤ 25</td><td>ranked</td><td></td></tr>
<tr><td><code>n192-grid12x16</code></td><td>12 × 16 grid, n ≤ 192, d ≥ 16</td><td>frontier ≤ 24</td><td>ranked</td><td>14 (Smaller member of a published family, checked by QArena; Ruiz et al. 2025, [165+8ℓ, 34+2ℓ, 22] at ℓ = −10: [85,14,22])</td></tr>
<tr><td><code>n256-grid16x24</code></td><td>16 × 24 grid, n ≤ 256, d ≥ 22</td><td>frontier ≤ 23</td><td>ranked</td><td>30 (Smaller member of a published family, checked by QArena; Ruiz et al. 2025, [165+8ℓ, 34+2ℓ, 22] at ℓ = −2: [149,30,22])</td></tr>
<tr><td><code>n429-grid60x8</code></td><td>60 × 8 grid, n ≤ 429, d ≥ 22</td><td>frontier ≤ 23</td><td>ranked</td><td>100 (Member of a published family, checked by QArena (this layout is the Baseline); Ruiz et al. 2025, [165+8ℓ, 34+2ℓ, 22] at ℓ = 33: [429,100,22])</td></tr>
</tbody>
</table>

## Baseline

`example/n256-grid16x24.json` is QArena's house baseline for `n256-grid16x24`; its exact result is shown above. Baselines and records for every instance are on the leaderboard: https://qarena.ai/b/catldpck/leaderboard

## Task statement

### Task

<p>A cat qubit stores a qubit in two coherent states of an oscillator. Its bit flips are exponentially suppressed, so a memory
made of cat qubits mostly has to correct phase flips, and a classical linear code does that. This board models phase flips only:
residual bit flips and the noise of the check circuits themselves are outside its score. Design such a code with local
checks: place n data qubits on distinct points of the instance's grid and choose parity checks, each acting on 2 to 4 data
qubits that fit in a 3 &times; 3 square of the grid. The code is the kernel of the check matrix H over GF(2), that is, the
patterns of phase flips that no check detects. Let k be its dimension and d its minimum distance. Every instance requires
d &ge; d_min. Among the codes that meet it, maximize k, the number of logical qubits.</p>

<p>The board <a href="https://qarena.ai/b/catldpc">cat-ldpc</a> uses the same grids, the same file format and the same verifier, and ranks
k&middot;d/n instead. That score also pays for distance above the requirement: on n256-grid16x24 the code [216,18,68] outranks
[149,30,22] there, although the second one holds 30 logical qubits against 18 at the required d = 22. Here distance above d_min earns
nothing, and k is limited by the data-qubit budget and the chip area.</p>

<ul>
<li>n016-grid4x4: 4 &times; 4 grid, at most 16 data qubits, d &ge; 4, frontier at most 25. A debug instance. (On cat-ldpc the same grid has no distance
requirement; here d &ge; 1 would let a code with no checks win with k = n.)</li>
<li>n064-grid8x8: 8 &times; 8 grid, at most 64 data qubits, d &ge; 8, frontier at most 25.</li>
<li>n192-grid12x16: grid 12 wide and 16 high, at most 192 data qubits, d &ge; 16, frontier at most 24.</li>
<li>n256-grid16x24: grid 16 wide and 24 high, at most 256 data qubits, d &ge; 22, frontier at most 23.</li>
<li>n429-grid60x8: grid 60 wide and 8 high, at most 429 data qubits, d &ge; 22, frontier at most 23. The published [429,100,22]
layout of Ruiz et al. (a box 59 qubits long and 8 high) fits it.</li>
</ul>

<p>The grid has open boundaries (no wraparound). Every data qubit may be in at most 4 checks. Only data qubits count: check
ancillas and their wiring are outside the model. The board certifies the classical phase-flip code only. It says nothing
about bit flips or about logical error rates under circuit noise.</p>

<p>Ruiz, Guillaud, Leverrier, Mirrahimi and Vuillot (<a href="https://arxiv.org/abs/2401.09541">arXiv:2401.09541</a>,
Nature Communications 2025) searched local codes of this kind and found a family [165 + 8&ell;, 34 + 2&ell;, 22] with checks of
weight at most 4 (weight 4 in the bulk) in 3 &times; 3 squares. These are automaton codes: every check has exactly one data qubit in its top row, so the
bottom rows can be set freely and fix everything above them. The frontier limit is defined under Submission file. It allows
orders that sweep strips about 10 or 11 data qubits wide when checks span three rows.</p>

### Submission file

<p>JSON structure:</p>

<pre>{"n": 6,
 "H": [[0, 2, 4], [1, 3, 5]],
 "xy": [[0, 0], [1, 0], [0, 1], [1, 1], [0, 2], [1, 2]],
 "order": [0, 1, 2, 3, 4, 5]}</pre>

<p>This shows the file structure only (two parity checks of weight 3, a [6,4,2] code). The verifier bundle contains
a complete accepted file for n256-grid16x24.</p>

<ul>
<li>The file is a UTF-8 JSON object without a byte-order mark and with exactly the keys <code>n</code>, <code>H</code>,
<code>xy</code> and <code>order</code>. Numbers are JSON integers, never floats or booleans. Duplicate keys, NaN and Infinity
are rejected. The file may have at most 20 MiB.</li>
<li><code>n</code> is the number of data qubits, from 1 to the instance's limit. Data qubits are numbered 0 to n &minus; 1.</li>
<li><code>H</code> lists at most 2n distinct checks. Each check is a strictly increasing list of 2 to 4 data qubits. Linearly
dependent checks are allowed. The list may be empty, and a data qubit may be in no check (it is then a codeword of
weight 1 by itself).</li>
<li><code>xy</code> gives each data qubit a distinct grid point <code>[x, y]</code> with 0 &le; x &lt; grid width and
0 &le; y &lt; grid height. For every check, the largest x minus the smallest x of its data qubits is at most 2, and the
same holds for y.</li>
<li>Every data qubit is in at most 4 checks.</li>
<li><code>order</code> is a permutation of 0 to n &minus; 1. A check is open from the position of its first data qubit in the
order to the position of its last one, both included. The frontier of the order is the largest number of checks open at one
position. It must not exceed the instance's limit.</li>
<li>Do not claim k, d or the frontier: the verifier computes them.</li>
</ul>

### Validation

<ul>
<li>The verifier checks the format, the grid points, the 3 &times; 3 locality and the weight of every check, the degree of every
data qubit, that no check repeats, that the order is a permutation and that its frontier is within the limit. A frontier
above the limit is a rejection.</li>
<li>k = n &minus; rank(H), computed exactly by Gaussian elimination over GF(2), must be at least 1.</li>
<li>d is computed exactly by a dynamic program along your order. After the first i data qubits of the order, a state is the
parity of every open check, and its value is the lowest weight of a nonzero assignment to those i qubits that leads to it.
Each new qubit is either 0 (state unchanged) or 1 (the parities of its checks flip and the weight grows by one). A check must
have even parity when it closes. States with equal parities are merged, which is exact because the rest of the computation
depends only on the open parities. At the end every check is closed, and the value left is d. The table has 2<sup>w</sup>
entries for frontier w. The order affects the running time and memory; d does not depend on it.</li>
<li>The verifier then rebuilds one codeword of weight d and checks it against every check before it reports anything. If d is
below the instance's requirement, the rejection lists that codeword.</li>
<li>Limits: 300 CPU seconds and 1 GB of memory. Memory sets the frontier limit. It depends only on n and the frontier w: n&middot;2<sup>w</sup>/8 bytes
to rebuild the codeword, plus about 7 bytes per table entry. Each instance's limit is the largest w at which the costliest file we could build
(the most data qubits the instance allows, frontier exactly w) stays within three quarters of the memory limit on both Linux machines
we measured: 418, 610, 606, 406 and 587 MB on n016, n064, n192, n256 and n429 on one PC core (numpy 1.26), 90 to 110 MB more with
numpy 2.5, and at most 7 CPU seconds, the slowest pattern of table updates included. One step more, the same file runs out of memory
on n064, n192 and n429; on n256 frontier 24 still fits (750 and 842 MB on the two machines) but leaves less than a quarter free. The n429 baseline, at frontier 14, takes 0.1 s and 35 MB. If a computation does
not finish, the result is an error, which is not ranked.</li>
<li>Until 2026-12-01 the frontier limit was 20 on every ranked instance (8 on n016), the value the cat-ldpc baselines use. QArena's audit
of its rules found that the verifier checks larger frontiers within its limits, so each instance now allows as much as its memory does.
Every file accepted before keeps its verdict and score, and a file refused only for its frontier may be submitted again.</li>
</ul>

### Scoring

<p>The score is k, the number of logical qubits, and higher ranks first. The file is accepted only if its exact minimum distance is at least
the instance's requirement. Equal k are ranked by fewer data qubits n, then by the lower maximum qubit degree (the most checks that
contain one data qubit), then by the earlier submission. The result also reports d, the exact fraction k&middot;d/n (the score of cat-ldpc; here it
does not rank), the frontier of your order and a codeword of weight d.</p>

<p>Placing two codes side by side on disjoint grid points adds their k and their n and keeps the smaller d. Here that raises the score as long as
the copies fit the grid and the limit on n, so a good file packs several codes of the right height into the grid. A file accepted on a ranked instance here is accepted on the cat-ldpc instance of the same name, and the other way round, because the grid, the limits and d_min are the same.</p>

### Baseline and reference scores

<div><table><tr><th>Instance</th><th>QArena's own construction, checked here</th><th>Reference</th></tr>
<tr><td>n016-grid4x4</td><td>[16,8,4], frontier 8, maximum degree 4 (found by a randomised greedy cover of all patterns of weight 1 to 3).</td><td>Debug instance</td></tr>
<tr><td>n064-grid8x8</td><td>[64,20,8], frontier 10: three automaton rectangles side by side, 2 &times; 8 (k = 4, n = 16) and two 4 &times; 6 (k = 8, n = 24 each), each with d &ge; 8.</td>
<td>No member of the Ruiz et al. distance-22 family fits: each needs at least 10 columns.</td></tr>
<tr><td>n192-grid12x16</td><td>[171,38,16], frontier 16: three automaton rectangles of height 9 and widths 6, 6 and 7 (the last one rotated), each with d &ge; 16.</td>
<td>Ruiz et al. family at &ell; = &minus;10: [85,14,22] on an 8 &times; 16 box, k = 14 (computed here)</td></tr>
<tr><td>n256-grid16x24</td><td>[250,48,22], frontier 14: two Ruiz et al. light-cone codes with check height 8, [101,18,22] and [149,30,22] (&ell; = &minus;8 and &minus;2), in two 8 &times; 24 boxes side by side.</td>
<td>Ruiz et al. family at &ell; = &minus;2: [149,30,22] on an 8 &times; 24 box, k = 30 (computed here)</td></tr>
<tr><td>n429-grid60x8</td><td>[429,100,22], frontier 14: the Ruiz et al. light-cone layout at &ell; = 33 (check height 8, a 59 &times; 8 box), a single code. Two members
side by side need 52 + &ell;<sub>1</sub> + &ell;<sub>2</sub> &le; 60 columns and give at most k = 84.</td>
<td>The same code: Ruiz et al. family at &ell; = 33, k = 100 (computed here). A submission that ties it shows as a tie.</td></tr></table></div>

<p>The Baseline on a leaderboard is the Reference code for n192, n256 and n429 (k = 14, 30 and 100; Ruiz et al.'s published family, scored here by QArena) and QArena's own construction for n016 and n064 (k = 8 and 20). The rectangle codes come from the search behind the cat-ldpc baselines (simulated annealing over automaton codes whose two bottom rows are
free), run for each width on increasing heights (40 s per run, 420 s for the heights just below the first success) until the exact distance reached the requirement; the shortest such height is used. A packing program then chose, for each grid, the set of codes
(rectangles of the search, rotated or not, and the light-cone codes) with the largest total k that fits the grid and the limit on n, and the smallest n among those. The
verifier and an independently written program (kernel enumeration and a Brouwer-Zimmermann search) agree on every baseline (the Brouwer-Zimmermann search runs in C at n429, where k = 100). Nothing here is a proof of optimality: a code that is not a direct sum, or a better packing, can beat these numbers.</p>

<p>The reference rows reproduce Ruiz et al. (arXiv:2401.09541v2) as described on the cat-ldpc statement: their Table 2 shapes were read from
the paper's source figures and the open-boundary light-cone layout of their Fig. 8 gives [165,34,22] exactly, in a box 26 qubits long that fits none of the first four instances, so the members that fit them use a
smaller &ell;; n429-grid60x8 holds the member &ell; = 33, [429,100,22], and its frontier stays 14 at every &ell;. Their distances are computed here.</p>

### Application

<p>A cat-qubit memory built to a target distance wants as many logical qubits as its data qubits and its chip area allow. Checks of weight at most 4
inside 3 &times; 3 squares need only the short-range couplings of a planar superconducting chip, as in the surface code.</p>

<p>On this board the degree of a data qubit is the number of checks that contain it (at most 4), and a check holds 2 to 4
data qubits. Both are degrees of the Tanner graph of the classical phase-flip code; check ancillas and their wiring are outside the model. In the model
of Ruiz et al. the connectivity degree of the processor is set by the weight of the stabilizers. A vendor's connectivity counts what a chip has to
provide: the neighbours each physical qubit can be coupled to. Alice &amp; Bob's roadmap
(<a href="https://alice-bob.com/roadmap">alice-bob.com/roadmap</a>, read 2026-11-20; announced 2026-11-18, see
<a href="https://quantumcomputingreport.com/alice-bob-accelerates-modular-cat-qubit-roadmap-to-200-logical-qubits-from-3600-physical-qubits-by-2030/">Quantum
Computing Report</a> and
<a href="https://thequantuminsider.com/2026/11/18/alice-bobs-updated-roadmap-targets-200-logical-qubits-from-3600-physical-qubits-by-2030/">The Quantum
Insider</a>) lists connectivity 2 and a repetition code for Helium (all cat qubits of the chip in a line), connectivity 3 to 4 and a repetition code for
Beryllium (up to four neighbours per qubit), and connectivity 5 with an LDPC plus repetition code for Carbon, planned for 2030 with 3,600 physical cat
qubits and 200 logical qubits (18 physical qubits per logical qubit, against 67 for a repetition code). It does not publish the LDPC code, its check
weights or its layout. The connectivity of five is therefore not a check degree of this board, the limits here are not the announced machine's, and a
record is a code under this board's model, not a design for that machine.</p>

## Repository contents

- `verifiers/`: the open verifier (`catldpck.py`), `run_one.py`, `common.py` and the modules they import
- `instances/catldpck/`: the registered instance files
- `example/`: an accepted example; `tests/`: the package self-test
- `boards.json`: this board's configuration; `requirements.txt`: verifier dependencies
- `LICENSE`, `NOTICE`, `SOURCES.md`: license and provenance; `PUBLIC_MANIFEST.json`: every file with its hash

## Discussion and contributions

Discussion of this task, and every proposal for it (a fix to the verifier, the tools or the documents, an idea, a result), goes to its discussion on QArena: https://qarena.ai/b/catldpck/discussion (QArena account). Issues, pull requests, discussions and the wiki are off in this repository; see `CONTRIBUTING.md`.

## License

Copyright 2026 The QArena authors. Licensed under the Apache License 2.0 (`LICENSE`), except where `SOURCES.md` names another license for a file. QArena is independent; no sponsorship by any company or university is implied.
