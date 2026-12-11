# K-NT Add-on: verification report

**Release:** 0.1.0a1 · 11 December 2026 · new implementation, not a published-result reproduction.

## Executed checks

- **25/25 Python unit tests passed** using standard-library `unittest`.
- C++14 standard-library header example compiled with `g++ -Wall -Wextra -pedantic` and passed its known similarity-transform check.
- Python and C++ returned matching scores for a non-identical descriptor pair (absolute difference **6.94 × 10⁻¹⁷**).
- The source example returned 13 deduplicated identity-correct point proposals under a known exact similarity transform, with zero maximum residual at printed precision.
- Exact KD-tree/reranking output matched full pairwise K-NT scoring on a small noisy synthetic fixture.

## Test coverage

Identity; translation/rotation/scale; reflection; reordered catalogue indices; exact descriptor formula; neighbour exclusion; original-input preservation; source/target orientation; unequal lists; pair deduplication; optional one-to-one adapter; sparse gate and strict error; ratio-only diagnostic; seed reproducibility of approximate mode; resource-limit failure; invalid parameters; duplicates/nonfinite data; collinear and tied-side triangles; legacy backend dispatch and unknown-backend failure; raw triangle output.

## Small deterministic diagnostic (not biological or astronomical validation)

Uniform synthetic 2-D points with known identities; seed 67; 20 source points; default k=5 and top 10 triangle proposals. The missing/added case removes four true targets and inserts three unrelated points. Precision is the fraction of **deduplicated proposed pairs** with the correct known identity; this is not correspondence recall or RANSAC success. Every scenario is a single small fixture, not a statistical benchmark.

| Synthetic condition | Correct / proposed pairs | Proposal precision | One-run matching time |
|---|---:|---:|---:|
| Exact similarity | 17/17 | 100.0% | 0.098 s |
| Small positional noise | 13/13 | 100.0% | 0.100 s |
| 4 missing + 3 added points | 10/10 | 100.0% | 0.095 s |

Times are descriptive one-run values in this sandbox, not performance guarantees or cross-method comparisons. No thresholds were selected from these diagnostic outputs.

## Environment

- Python: 3.14.4
- NumPy: 2.5.5
- SciPy: 1.18.1
- Platform: Linux-6.12.119-fly-x86_64-with-glibc2.43
- Compiler: g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0

## Packaging / limits

The pure-Python wheel is assembled in standard wheel format using the standard library because build tooling is unavailable here. Its RECORD hashes are checked, its files extracted to a clean temporary directory, and the same tests run against that extracted package. The package installer itself is not run. The source has a standard setuptools `pyproject.toml` and a supplied GitHub Actions matrix for Python 3.10/3.12/3.13; that remote matrix has **not** been run.

OpenCV is not installed here. The optional `findHomography` integration example is therefore documented but unexecuted. No native third-party Groth/Valdes package or existing observatory/GUI application was modified; real legacy callbacks must be adapted once to the stated pair-array contract. The C++ header is a descriptor/scorer, not a complete C++ matcher.

No original 60-pair dataset was supplied, no thesis performance was reproduced, and no automated AdaBoost alignment acceptance is shipped. Similarity invariance does not establish arbitrary affine/projective robustness. Do not treat proposals as validated biological correspondences without downstream robust fitting and independent evaluation.

## Code license

The new implementation/docs are supplied under MIT terms. The thesis, original project and data are not included or relicensed. Confirm contributor metadata and your preferred release license before public publication.

## Completed release checks

Wheel RECORD hashes validated; extracted-wheel imports and all 25 tests passed. The C++ header is included both in the source include/ directory and the installed Python package include/ directory. No dependency installation or public publication was performed.
