import unittest
import warnings
import numpy as np
from knt_match import (match_points, match_with_backend, build_features,
                       describe_triangle, score_descriptors, TriangleBudgetError)
from knt_match.core import _nearest_scores

class KNTTests(unittest.TestCase):
    def setUp(self):
        self.p = np.random.default_rng(713).uniform(-40, 100, (13, 2))
        a = .41
        self.R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        self.q = 1.3*self.p @ self.R.T + [130, -27]

    def test_identity(self):
        r = match_points(self.p, self.p)
        np.testing.assert_array_equal(r.source_triangles, r.target_triangles)
        np.testing.assert_allclose(r.scores, 0, atol=1e-12)

    def test_similarity(self):
        r = match_points(self.p, self.q)
        np.testing.assert_array_equal(r.source_triangles, r.target_triangles)
        self.assertLess(r.scores.max(), 1e-12)

    def test_reordered_target(self):
        perm = np.random.default_rng(19).permutation(len(self.p))
        r = match_points(self.p, self.q[perm])
        np.testing.assert_array_equal(r.source_triangles, perm[r.target_triangles])

    def test_reflection(self):
        q = self.p * [-1, 1] + [3, 4]
        r = match_points(self.p, q)
        np.testing.assert_array_equal(r.source_triangles, r.target_triangles)

    def test_sparse_fallback(self):
        with self.assertWarns(RuntimeWarning):
            r = match_points(self.p[:8], self.q[:8], k_neighbors=5)
        self.assertEqual(r.effective_neighbors, 0)

    def test_strict_sparse(self):
        with self.assertRaises(ValueError):
            match_points(self.p[:8], self.q[:8], sparse='raise')

    def test_gate_boundary(self):
        self.assertEqual(match_points(self.p[:9], self.q[:9]).effective_neighbors, 5)

    def test_point_pair_dedup(self):
        r = match_points(self.p, self.q)
        p = r.point_matches()
        self.assertEqual(len(set(zip(p.source_indices,p.target_indices))), len(p.source))
        self.assertGreater(p.votes.sum(), len(p.source))
        np.testing.assert_array_equal(p.source_indices, p.target_indices)

    def test_one_to_one(self):
        p = match_points(self.p, self.q).point_matches(one_to_one=True)
        self.assertEqual(len(np.unique(p.source_indices)), len(p.source))
        self.assertEqual(len(np.unique(p.target_indices)), len(p.target))

    def test_caller_unchanged(self):
        before = self.p.copy()
        match_points(self.p, self.q)
        np.testing.assert_array_equal(self.p, before)

    def test_triangle_limit(self):
        with self.assertRaises(TriangleBudgetError):
            match_points(self.p, self.q, max_triangles=2)

    def test_opt_in_sample_reproducible(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            a = match_points(self.p,self.q,max_triangles=60,triangle_mode='sample')
            b = match_points(self.p,self.q,max_triangles=60,triangle_mode='sample')
        self.assertTrue(a.approximate)
        np.testing.assert_array_equal(a.source_triangles,b.source_triangles)
        np.testing.assert_array_equal(a.target_triangles,b.target_triangles)

    def test_kd_exact_matches_bruteforce(self):
        a = build_features(self.p[:10],k_neighbors=5)
        q = self.p[:10] + np.random.default_rng(31).normal(0,3,(10,2))
        b = build_features(q,k_neighbors=5)
        ids,scores = _nearest_scores(a,b,.1,100000)
        dist = np.linalg.norm(a.ratios[:,None,:]-b.ratios[None,:,:],axis=2)
        dist += .1*np.abs(a.neighbours[:,None,:]-b.neighbours[None,:,:]).sum(axis=2)
        np.testing.assert_array_equal(ids,dist.argmin(axis=1))
        np.testing.assert_allclose(scores,dist.min(axis=1),atol=1e-14)

    def test_score_formula(self):
        self.assertAlmostEqual(score_descriptors([0,0],[1,2],[3,4],[2,4]),5.3)

    def test_descriptor_similarity(self):
        va,ra,na=describe_triangle(self.p,[0,1,2])
        vb,rb,nb=describe_triangle(self.q,[0,1,2])
        np.testing.assert_array_equal(va,vb)
        np.testing.assert_allclose(ra,rb)
        np.testing.assert_allclose(na,nb)

    def test_triangle_vertices_excluded_from_neighbours(self):
        p=np.array([[0,0],[4,0],[1,2],[9,3],[7,-2],[3,8]],float)
        vertices,r,n=describe_triangle(p,[0,1,2],k_neighbors=3)
        longest=max(np.linalg.norm(p[i]-p[j]) for i,j in [(0,1),(0,2),(1,2)])
        expected=sorted(np.linalg.norm(p[vertices[0]]-p[i])/longest for i in [3,4,5])
        np.testing.assert_allclose(n,expected)

    def test_degenerate_inputs(self):
        for p in [np.array([[0,0],[1,0],[2,0]]),np.array([[0,0],[1,0],[0,1]])]:
            with self.assertRaises(ValueError):build_features(p,k_neighbors=0)

    def test_duplicate_and_nonfinite(self):
        for p in [np.array([[0,0],[0,0],[1,2]]),np.array([[0,0],[1,0],[np.nan,2]])]:
            with self.assertRaises(ValueError):match_points(p,self.q)

    def test_invalid_parameters(self):
        for kwargs in [dict(top_s=0),dict(k_neighbors=0),dict(k_neighbors=1.2),
                       dict(neighbor_weight=-.1),dict(method='groth'),dict(triangle_mode='bad')]:
            with self.assertRaises(ValueError):match_points(self.p,self.q,**kwargs)

    def test_backend_passthrough(self):
        def legacy(a,b,flag=None):
            self.assertEqual(flag,42)
            return a[:4],b[:4]
        a,b=match_with_backend(self.p,self.q,backend='groth',legacy_backends={'groth':legacy},flag=42)
        np.testing.assert_array_equal(a,self.p[:4]);np.testing.assert_array_equal(b,self.q[:4])

    def test_missing_backend(self):
        with self.assertRaises(ValueError):match_with_backend(self.p,self.q,backend='groth')

    def test_backend_knt(self):
        a,b=match_with_backend(self.p,self.q,backend='knt')
        np.testing.assert_allclose(1.3*a@self.R.T+[130,-27],b)

    def test_unequal_lists_orientation(self):
        r=match_points(self.p,self.q[:11])
        np.testing.assert_array_equal(r.source,self.p)
        np.testing.assert_array_equal(r.target,self.q[:11])
        self.assertLess(r.source_triangles.max(),len(self.p))
        self.assertLess(r.target_triangles.max(),11)

    def test_ratio_baseline(self):
        r=match_points(self.p,self.q,method='triangle_ratio')
        self.assertEqual(r.effective_neighbors,0)
        np.testing.assert_array_equal(r.source_triangles,r.target_triangles)

    def test_raw_pairs(self):
        r=match_points(self.p,self.q)
        a,b=r.triangle_pairs()
        self.assertEqual(a.shape,(30,2));self.assertEqual(b.shape,(30,2))

if __name__=='__main__':unittest.main()
