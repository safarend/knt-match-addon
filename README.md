# K-NT Matching Add-on · 0.1.0a1

[![PyPI 0.1.0a1](https://img.shields.io/badge/PyPI-0.1.0a1-blue)](https://pypi.org/project/knt-match-addon/0.1.0a1/)

**Available on [PyPI](https://pypi.org/project/knt-match-addon/0.1.0a1/) and [GitHub Releases](https://github.com/safarend/knt-match-addon/releases/tag/v0.1.0a1).**

**Give users of Groth/Valdes-style point matching a K-NT option without replacing their image detection or RANSAC stage.** This is a new implementation of the documented method in Safar A. Alqahtani’s 2016 thesis, not a repackaging of the complete original C++ application.

Included:

- Python matcher for two `N×2` coordinate arrays;
- a backend router for retaining your existing Groth/Valdes implementations;
- single-triangle descriptor/scorer functions for adding K-NT to an existing triangle loop;
- a dependency-free C++14 descriptor/scorer header for existing C++ applications;
- tests, runnable examples, source notes and an MIT license for this new implementation.

**Not included:** automatic installation into a named astronomy application, original colony images, an image segmenter, an AdaBoost validator, or a claim to reproduce the thesis’s 98.3% registration result. No complete Groth or FOCAS implementation is impersonated by an alias.

## Install

Python 3.10+; NumPy 1.23+ and SciPy 1.9+. Use a virtual environment for your own project.

Install the published alpha from **[PyPI](https://pypi.org/project/knt-match-addon/0.1.0a1/)**:

```bash
python -m pip install knt-match-addon==0.1.0a1
```

The version is pinned because this is a pre-release. The distribution name is
`knt-match-addon`; import it as `knt_match`.

Alternatively, download the wheel/source from [GitHub Releases](https://github.com/safarend/knt-match-addon/releases/tag/v0.1.0a1).
For future release automation see [PUBLISHING.md](PUBLISHING.md). Original dataset
accuracy has not been reproduced by this add-on; retain downstream geometric validation.

## A. Replace only the point-matching stage

Your detector continues to produce colony or star coordinates; your RANSAC continues to fit the alignment.

```python
from knt_match import match_points

# source_points and target_points: arrays of [x, y], same coordinate units.
result = match_points(source_points, target_points, k_neighbors=5, top_s=10)
source_xy, target_xy = result.as_pairs()
# Feed source_xy, target_xy to your existing robust alignment stage.
```

`as_pairs()` deduplicates identical point-pair proposals and retains conflicting proposals for a robust estimator. It does NOT claim all returned pairs are correct. `point_matches()` additionally returns original indices and triangle vote counts. `as_pairs(one_to_one=True)` is available as an explicitly optional greedy conflict-resolution policy; it is not part of the thesis method. `triangle_pairs()` preserves all selected triangle vertices, including repetitions, for inspecting the raw proposal output.

For an existing OpenCV environment:

```python
import cv2
# Check sufficient distinct, nondegenerate correspondences before fitting.
H, inliers = cv2.findHomography(source_xy, target_xy, cv2.RANSAC, 3.0)
# Reject None/degenerate H; check inliers and held-out residuals.
```

OpenCV is optional and is not imported by this add-on. The example call is illustrative, not tested here because OpenCV is absent from the build environment. Keep your own physically appropriate transform model; do not switch a similarity/affine pipeline to a homography just because the thesis used one. Triangle centroids are deliberately not added as artificial observations.

## B. Give existing users a single configuration switch

Wrap each legacy implementation **once** so it returns `(source_xy, target_xy)` in input order. Native Groth/Valdes APIs differ; these wrappers are the only project-specific piece.

```python
from knt_match import match_with_backend

# These are YOUR adapters, not functions supplied by the add-on:
legacy = {"groth": existing_groth_pairs, "valdes": existing_valdes_pairs}

BACKEND = "knt"   # keep "groth" or "valdes" to retain an existing implementation
source_xy, target_xy = match_with_backend(
    source_points, target_points,
    backend=BACKEND, legacy_backends=legacy,
)
# Existing alignment code stays unchanged.
```

Additional keyword arguments are passed only to the selected backend. Keep different backends’ parameter dictionaries separate. Legacy outputs are returned unchanged; the caller’s adapters must conform to the coordinate-pair contract. The built-in `method="triangle_ratio"` option is just a Valdes-style ratio-only diagnostic, **not** the complete original Valdes/FOCAS algorithm. There is no built-in `method="groth"` alias.

## C. Already have triangle enumeration? Add just the descriptor and score

```python
from knt_match import describe_triangle, score_descriptors

# Source and target triangles use original point-array indices.
va, ra, na = describe_triangle(source_points, source_triangle_indices, k_neighbors=5)
vb, rb, nb = describe_triangle(target_points, target_triangle_indices, k_neighbors=5)
score = score_descriptors(ra, na, rb, nb)  # smaller = better
# Compare canonical va[j] with vb[j], retain low-score triangle pairs.
```

Call `describe_triangle` outside the inner triangle-pair comparison loop and cache its output. For large Python workflows use `build_features` or `match_points` instead: those batch description and use an exact KD-tree lower-bound search plus final K-NT reranking. Single-triangle calls validate the entire point list for safety and are not the optimized batch route.

## D. C++ integration without Python

`include/knt_descriptor.hpp` is standard-library-only C++14. Keep your existing triangle enumerator and RANSAC code:

```cpp
#include "knt_descriptor.hpp"
// all_source/all_target: std::vector<knt::Point>
std::size_t k = knt::use_neighbors(all_source.size(), all_target.size(), 5) ? 5 : 0;
auto a = knt::describe(all_source, source_triangle_ids, k);
auto b = knt::describe(all_target, target_triangle_ids, k);
double score = knt::score(a, b);  // rank ascending
// Use a.vertices[j] -> b.vertices[j] as canonical correspondences.
```

Cache each descriptor once, outside the pairwise ranking loop. This header intentionally does **not** supply a C++ triangle enumerator, matcher, GUI plugin or aligner. Unlike the Python batch API, it does not scan the entire point list for duplicate coordinates; deduplicate and validate catalogues once at your input boundary. It throws for invalid/nonfinite descriptors, tied-side/collinear triangles and insufficient neighbours. Catch exceptions and skip unusable triangles.

Build the included example from the source root:

```bash
g++ -std=c++14 -O2 -I include examples/cpp_adapter.cpp -o cpp_adapter
./cpp_adapter
```

The wheel includes the same header. `python -c "import knt_match; print(knt_match.get_include())"` gives its installed include directory.

## Safety defaults and limitations

- **Thesis settings:** `k_neighbors=5`, `top_s=10`, `neighbor_weight=0.1`. The documented score is `L2([b/a,c/a] difference) + 0.1 * L1(normalized neighbour-distance difference)`.
- **Sparse input:** follows the strict printed-code gate `min(N,M)-3 > k`. With k=5, both lists need **at least 9 points**. Otherwise the default warns and falls back to triangle ratios; `sparse="raise"` rejects instead. `result.effective_neighbors` records what actually happened. Direct descriptor functions require the requested number of non-triangle neighbours but do not apply the whole-match gate automatically.
- **Geometric stability:** exact translations, rotations, uniform scaling and reflection preserve ideal signatures. Arbitrary shear/projective warps, positional noise, missing/new points and symmetric patterns can break correspondence. There are no guaranteed star-catalogue or colony-assay accuracy claims.
- **Symmetry:** collinear, near-degenerate and tied-side triangles are skipped rather than receiving an arbitrary unstable vertex identity. Completely unusable input raises. This is an explicit safety change from the thesis’s tie-handling branches.
- **Resource budget:** the default is exhaustive generation, capped at **50,000 candidate triangles per list** before filtering. Too many raises `TriangleBudgetError`; no silent truncation. For example 200 points have 1,313,400 triangles. `triangle_mode="sample"` opts into seeded approximate sampling, with a warning and `result.approximate=True`. It is not the exhaustive thesis method. Increasing the cap can be expensive.
- **Exact search, bounded resources:** the Python search uses a mathematically valid Euclidean lower bound and exact score reranking, not ordinary nearest-neighbour matching on a substituted distance. A per-query candidate budget raises rather than silently approximates. Worst-case cost remains high in highly ambiguous patterns. Floating-point tolerance is used at the radius boundary.
- **Coordinates:** finite unique `N×2` lists; N>=3. Input arrays are copied, original indexing is preserved, and source/target output order is never silently inverted. By default matching queries the smaller triangle set, like the printed application. `direction="source"` forces source-to-target proposals. No pixel axis, origin or angular-coordinate conversion is performed: project sky coordinates into a locally appropriate 2-D plane yourself.
- **No automatic acceptance:** downstream RANSAC, geometric validation and a failure policy remain essential. A low matching score or a triangle vote count is not a calibrated probability.

## Tests and citation

```bash
python -m unittest discover -s tests -v
python examples/switch_backend.py
```

See `TEST_REPORT.md` for the actual tested environment and results. `METHOD_NOTES.md` maps design decisions to thesis pages and separates method fidelity from engineering choices. Cite Alqahtani’s 2016 thesis and identify add-on version **0.1.0a1**; `CITATION.cff` is supplied. The related preliminary paper is DOI **10.1109/IVCNZ.2015.7761512**. This alpha release is ready for integration trials, not a substitute for independent domain validation.
