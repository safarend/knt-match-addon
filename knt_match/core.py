"""K-NT point-pattern matcher: new implementation of Alqahtani (2016).

Uses the documented Euclidean triangle-space score + neighbour L1 penalty / 10.
Not a bit-for-bit port of the complete thesis application. See METHOD_NOTES.md.
"""
from dataclasses import dataclass
from itertools import combinations
from math import comb
import warnings
import numpy as np
from scipy.spatial import cKDTree


class TriangleBudgetError(ValueError):
    """Exhaustive generation would exceed an explicit safety budget."""


def _integer(value, name, minimum):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _points(value):
    a = np.asarray(value, dtype=np.float64)
    if a.ndim != 2 or a.shape[1] != 2 or len(a) < 3:
        raise ValueError("points must have shape (N, 2), N >= 3")
    if not np.isfinite(a).all():
        raise ValueError("points must be finite")
    if len(np.unique(a, axis=0)) != len(a):
        raise ValueError("duplicate point coordinates are not supported; deduplicate first")
    # A copy keeps the caller's arrays unchanged.
    return a.copy()


@dataclass(frozen=True)
class TriangleFeatures:
    vertices: np.ndarray
    ratios: np.ndarray
    neighbours: np.ndarray
    approximate: bool = False


@dataclass(frozen=True)
class PointMatches:
    source_indices: np.ndarray
    target_indices: np.ndarray
    votes: np.ndarray
    source: np.ndarray
    target: np.ndarray


@dataclass(frozen=True)
class MatchResult:
    source: np.ndarray
    target: np.ndarray
    source_triangles: np.ndarray
    target_triangles: np.ndarray
    scores: np.ndarray
    effective_neighbors: int
    approximate: bool
    source_triangle_count: int
    target_triangle_count: int

    def point_matches(self, *, one_to_one=False):
        """Deduplicate repeated PAIRS and count their triangle votes.

        Default preserves conflicting proposals for a robust estimator. Setting
        one_to_one=True greedily resolves conflicts by votes then proposal rank;
        this is an optional adapter policy, NOT a thesis K-NT stage.
        """
        votes = {}
        for a, b in zip(self.source_triangles.ravel(), self.target_triangles.ravel()):
            key = (int(a), int(b))
            votes[key] = votes.get(key, 0) + 1
        ranked = sorted(votes, key=lambda key: -votes[key])  # stable first occurrence tie-break
        if one_to_one:
            keep, used_a, used_b = [], set(), set()
            for a, b in ranked:
                if a not in used_a and b not in used_b:
                    keep.append((a, b)); used_a.add(a); used_b.add(b)
            ranked = keep
        a = np.asarray([p[0] for p in ranked], dtype=np.int64)
        b = np.asarray([p[1] for p in ranked], dtype=np.int64)
        return PointMatches(a, b, np.asarray([votes[p] for p in ranked], dtype=np.int64),
                            self.source[a].copy(), self.target[b].copy())

    def as_pairs(self, *, one_to_one=False):
        """Return (source_xy, target_xy) for an existing alignment/RANSAC stage."""
        p = self.point_matches(one_to_one=one_to_one)
        return p.source, p.target

    def triangle_pairs(self):
        """Return raw triangle-vertex pairs, including repeated support."""
        return (self.source[self.source_triangles].reshape(-1, 2).copy(),
                self.target[self.target_triangles].reshape(-1, 2).copy())


def describe_triangle(points, vertices, *, k_neighbors=5, degeneracy_tol=1e-10):
    """Describe ONE existing triangle without enumerating other triangles.

    Returns canonical vertex indices, [b/a, c/a], sorted normalized neighbour
    distances. All triangle vertices are excluded from neighbours. Raises on
    collinear or tied-side triangles. Intended for existing Groth/Valdes loops.
    """
    p = _points(points)
    k = _integer(k_neighbors, "k_neighbors", 0)
    ids = np.asarray(vertices)
    if ids.shape != (3,) or not np.issubdtype(ids.dtype, np.integer):
        raise ValueError("vertices must be three integer indices")
    if len(set(ids.tolist())) != 3 or np.any(ids < 0) or np.any(ids >= len(p)):
        raise ValueError("triangle indices must be distinct and in bounds")
    f = _describe(p, ids.reshape(1, 3), k, degeneracy_tol, False)
    if not len(f.vertices):
        raise ValueError("triangle is collinear, numerically degenerate, or has tied side lengths")
    return f.vertices[0].copy(), f.ratios[0].copy(), f.neighbours[0].copy()


def score_descriptors(ratios_a, neighbors_a, ratios_b, neighbors_b, *, neighbor_weight=0.1):
    """Thesis-documented score; lower is better. Neighbour arrays must match."""
    ra, rb = np.asarray(ratios_a, float), np.asarray(ratios_b, float)
    na, nb = np.asarray(neighbors_a, float), np.asarray(neighbors_b, float)
    if ra.shape != (2,) or rb.shape != (2,) or na.ndim != 1 or na.shape != nb.shape:
        raise ValueError("expected two ratio coordinates and equal-length neighbour vectors")
    if not all(np.isfinite(x).all() for x in (ra, rb, na, nb)):
        raise ValueError("descriptor values must be finite")
    if not np.isfinite(neighbor_weight) or neighbor_weight < 0:
        raise ValueError("neighbor_weight must be finite and nonnegative")
    return float(np.linalg.norm(ra-rb) + neighbor_weight*np.abs(na-nb).sum())


def _describe(p, triplets, k, tol, approximate):
    if not np.isfinite(tol) or tol <= 0:
        raise ValueError("degeneracy_tol must be positive and finite")
    if k > len(p)-3:
        raise ValueError("not enough non-triangle neighbours")
    points = p[triplets]
    opposite = np.linalg.norm(points[:, [1, 2, 0]] - points[:, [2, 0, 1]], axis=2)
    order = np.argsort(-opposite, axis=1, kind="stable")
    sides = np.take_along_axis(opposite, order, axis=1)
    a, b, c = sides.T
    ab, ac = points[:, 1]-points[:, 0], points[:, 2]-points[:, 0]
    area2 = np.abs(ab[:, 0]*ac[:, 1] - ab[:, 1]*ac[:, 0])
    valid = (a > 0) & (area2 > tol*a*a) & ((a-b) > tol*a) & ((b-c) > tol*a)
    triplets, order, a, b, c = triplets[valid], order[valid], a[valid], b[valid], c[valid]
    # v1 = shortest/longest intersection = vertex opposite intermediate side.
    canonical = np.take_along_axis(triplets, order[:, [1, 0, 2]], axis=1)
    ratios = np.column_stack((b/a, c/a))
    neighbors = np.empty((len(canonical), k), dtype=float)
    if k and len(canonical):
        tree = cKDTree(p)
        # k+3 contains enough points after excluding all three triangle vertices.
        dist, indices = tree.query(p[canonical[:, 0]], k=k+3)
        for i, (d, ids) in enumerate(zip(dist, indices)):
            keep = ~np.isin(ids, canonical[i])
            neighbors[i] = np.sort(d[keep])[:k] / a[i]
    return TriangleFeatures(canonical, ratios, neighbors, approximate)


def build_features(points, *, k_neighbors=5, max_triangles=50000,
                   triangle_mode="exhaustive", random_state=0, degeneracy_tol=1e-10):
    """Build triangle signatures. Sampling is opt-in and explicitly approximate."""
    p = _points(points)
    k = _integer(k_neighbors, "k_neighbors", 0)
    budget = _integer(max_triangles, "max_triangles", 1)
    seed = _integer(random_state, "random_state", 0)
    if triangle_mode not in ("exhaustive", "sample"):
        raise ValueError("triangle_mode must be 'exhaustive' or 'sample'")
    total = comb(len(p), 3)
    approximate = total > budget
    if approximate and triangle_mode == "exhaustive":
        raise TriangleBudgetError(f"{total:,} triangles exceed max_triangles={budget:,}; "
                                  "raise the budget explicitly or opt into triangle_mode='sample'")
    if not approximate:
        triplets = np.asarray(list(combinations(range(len(p)), 3)), dtype=np.int64)
    else:
        warnings.warn("Sampling triangles: results are approximate, not exhaustive thesis K-NT.",
                      RuntimeWarning, stacklevel=2)
        rng, chosen = np.random.default_rng(seed), set()
        while len(chosen) < budget:
            chosen.add(tuple(sorted(rng.choice(len(p), 3, replace=False).tolist())))
        triplets = np.asarray(sorted(chosen), dtype=np.int64)
    f = _describe(p, triplets, k, degeneracy_tol, approximate)
    if not len(f.vertices):
        raise ValueError("no usable nondegenerate, untied-side triangles remain")
    return f


def _nearest_scores(a, b, weight, candidate_budget):
    """Exact L2(ratios)+weighted-L1(neighbours) nearest neighbour.

    Combined Euclidean distance is a lower bound for this score. An initial
    candidate provides an upper bound. Radius queries therefore retain every
    possible better match; final reranking uses the actual K-NT score.
    """
    av = np.column_stack((a.ratios, weight*a.neighbours))
    bv = np.column_stack((b.ratios, weight*b.neighbours))
    tree = cKDTree(bv)
    _, initial = tree.query(av)
    upper = np.linalg.norm(a.ratios-b.ratios[initial], axis=1)
    if a.neighbours.shape[1]:
        upper += weight*np.abs(a.neighbours-b.neighbours[initial]).sum(axis=1)
    nearest = np.empty(len(av), dtype=np.int64)
    scores = np.empty(len(av), dtype=float)
    for i, (point, radius) in enumerate(zip(av, upper)):
        ids = sorted(tree.query_ball_point(point, radius + 1e-12*(1+radius)))
        if len(ids) > candidate_budget:
            raise TriangleBudgetError("exact reranking candidate budget exceeded; "
                                      "raise max_candidates explicitly or reduce the input")
        ids = np.asarray(ids, dtype=np.int64)
        values = np.linalg.norm(a.ratios[i]-b.ratios[ids], axis=1)
        if a.neighbours.shape[1]:
            values += weight*np.abs(a.neighbours[i]-b.neighbours[ids]).sum(axis=1)
        j = int(np.argmin(values))
        nearest[i], scores[i] = ids[j], values[j]
    return nearest, scores


def match_points(source, target, *, method="knt", k_neighbors=5, top_s=10,
                 neighbor_weight=0.1, sparse="triangle_only", direction="smaller",
                 max_triangles=50000, triangle_mode="exhaustive", random_state=0,
                 max_candidates=100000, degeneracy_tol=1e-10):
    """Match two N×2 point lists; return ranked triangle and point proposals.

    method='triangle_ratio' is ONLY the local Valdes-style ratio baseline, not
    the complete original FOCAS implementation. 'groth'/'valdes' are deliberately
    not aliases. Use an existing backend through match_with_backend instead.
    """
    src, dst = _points(source), _points(target)
    k = _integer(k_neighbors, "k_neighbors", 1)
    top_s = _integer(top_s, "top_s", 1)
    candidate_budget = _integer(max_candidates, "max_candidates", 1)
    _integer(random_state, "random_state", 0)
    if method not in ("knt", "triangle_ratio"):
        raise ValueError("method must be 'knt' or 'triangle_ratio'; legacy backends are not reimplemented")
    if sparse not in ("triangle_only", "raise") or direction not in ("smaller", "source"):
        raise ValueError("invalid sparse or direction policy")
    if not np.isfinite(neighbor_weight) or neighbor_weight < 0:
        raise ValueError("neighbor_weight must be finite and nonnegative")
    effective_k = k if method == "knt" else 0
    # Preserve the STRICT gate printed on thesis p.123, not just 'enough' neighbours.
    if effective_k and min(len(src), len(dst))-3 <= k:
        if sparse == "raise":
            raise ValueError(f"thesis neighbour gate requires both lists to have more than {k+3} points")
        warnings.warn("Sparse inputs: using triangle-ratio-only fallback (thesis strict gate).",
                      RuntimeWarning, stacklevel=2)
        effective_k = 0
    kwargs = dict(k_neighbors=effective_k, max_triangles=max_triangles,
                  triangle_mode=triangle_mode, random_state=random_state, degeneracy_tol=degeneracy_tol)
    a, b = build_features(src, **kwargs), build_features(dst, **kwargs)
    flipped = direction == "smaller" and len(a.vertices) > len(b.vertices)
    query, database = (b, a) if flipped else (a, b)
    indices, scores = _nearest_scores(query, database, neighbor_weight, candidate_budget)
    selected = np.argsort(scores, kind="stable")[:top_s]
    qa, db = query.vertices[selected], database.vertices[indices[selected]]
    sa, tb = (db, qa) if flipped else (qa, db)
    return MatchResult(src, dst, sa.copy(), tb.copy(), scores[selected].copy(),
                       effective_k, a.approximate or b.approximate, len(a.vertices), len(b.vertices))


def match_with_backend(source, target, *, backend="knt", legacy_backends=None, **kwargs):
    """Return coordinate pairs for one switch between existing and K-NT matchers.

    Legacy callbacks must already return (source_xy, target_xy), in that order;
    adapt their native output once. Extra kwargs are forwarded only to the chosen
    callback. This is not automatic integration with any third-party package.
    """
    if backend == "knt":
        return match_points(source, target, **kwargs).as_pairs()
    callbacks = {} if legacy_backends is None else legacy_backends
    if backend not in callbacks or not callable(callbacks[backend]):
        raise ValueError(f"no callable registered for legacy backend {backend!r}")
    return callbacks[backend](source, target, **kwargs)
