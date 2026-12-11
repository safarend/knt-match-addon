# Method provenance and implementation choices

Primary source: Safar A. Alqahtani, *Automatic Alignment and Comparison of Petri Dish Images Containing Cell Colonies*, Massey University, February 2016; supplied as `uploads/Safar Thesis.pdf` in this project.

This add-on is a new implementation of the documented algorithm, **not a verified bit-for-bit port**. No original image dataset was provided and the thesis’s reported 60-pair results have not been reproduced. The algorithm is identified as K-NT and credited to Alqahtani; no accuracy claims are transferred to this package.

## Preserved choices

| Choice | Thesis evidence | Implementation |
|---|---|---|
| Triangle-space descriptor | pp. 50–51; printed code pp. 114–116 | Sort side lengths a>b>c; use `[b/a,c/a]` |
| Anchor and vertex identities | Listing 3.3 p. 51, code pp. 114–115 | v1 = intersection of longest and shortest sides; v2 = shortest/intermediate; v3 = longest/intermediate |
| Local context | pp. 50–51; code pp. 114–115 | Sorted distances from v1 to non-triangle points, divided by a |
| Penalty | Listing 3.4 p. 52; code p. 117 | Sum absolute differences of neighbour distances, divided by 10 |
| Triangle-space distance | p. 52 calls this Euclidean | L2 distance; helper `Point2d_d_s` in printed original was not independently resolved here. A squared-distance legacy convention would require explicit changes and new tests. |
| Parameters | p. 52 and Table 4.3 p. 62 | k=5 default; top 10 triangle matches; k=8 supported |
| Low-count fallback | printed code p. 123 | Strict `size-3 > k` in both lists; warn and fall back to ratios or raise |
| Search direction | printed code p. 123 | Query smaller triangle collection by default, then restore caller input orientation |
| Output | pp. 54–55 | Canonical triangle vertices available; deduplicated point-pair adapter additionally provided |

## Explicit engineering changes / choices

1. Tied-side and nearly degenerate triangles are rejected. This avoids silently unstable canonical vertex identities; the original code uses comparison branches with a final tie-catching branch. Tolerance defaults to `1e-10` relative to the largest side (area uses side squared).
2. Nearest-neighbour search is accelerated with a lower-bound KD-tree, followed by exact score reranking. For descriptor `(r,n)`, set `z=(r,w*n)`. Then `||delta z||2 <= ||delta r||2 + w*||delta n||1`. An initial candidate score is an upper bound; all better candidates lie within that bound in z-space. Radius queries therefore preserve the exact scoring objective, up to stated floating-point boundary tolerance. A test checks against exhaustive pairwise scoring.
3. Resource limits raise rather than silently discard candidates. Seeded random triangle sampling is an explicit approximate mode, distinct from exact exhaustive generation. Neighbour descriptors still refer to the full input point list, not only sampled triangles.
4. `point_matches()` consolidates repeated identical pairs and records votes; it does not pretend repeated triangles are independent evidence. Optional one-to-one greedy assignment is an adapter convenience, not the original method.
5. No triangle centroids are added. Their use as extra points would supply dependent observations and is not generally consistent with a projective map.
6. No original AdaBoost classifier is shipped. The printed training-feature semantics and final call site need reconciliation (pp. 63–64, 99–101, 127). Shipping it as a trustworthy automatic acceptance validator would overstate what has been verified.
7. `triangle_ratio` is clearly labelled a local ratio-only diagnostic, not Groth or a complete FOCAS/Valdes reproduction. The router preserves users’ real legacy callbacks instead of replacing them with look-alikes.
8. MIT terms apply to this new implementation/docs only. The thesis and third-party libraries are not included or relicensed. Before making a public research release, confirm author attribution, contributor details and the preferred software license.

## Integration boundaries

The Python API is a **point-array adapter**. The C++ header is a **descriptor/scorer adapter**. Neither is an application-specific plugin for an existing star catalogue, GUI or observatory pipeline. For a native Groth/Valdes package, adapt its input/output once, retain its detector and robust alignment stages, and expose K-NT as one extra backend. Decide independently whether local context should be computed on a selected catalogue subset or the full catalogue; that choice affects the method and must be recorded.

Revalidate on actual astronomical or colony images before adoption. Similarity invariance does not imply affine/projective invariance, and missing/new neighbours can alter signatures. A convincing release should score unique identities, registration residuals, failure rates and runtime on independent real data, keeping preprocessing and parameter tuning comparable between backends.
