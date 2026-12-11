"""Run from source root: python examples/switch_backend.py"""
import numpy as np
from knt_match import match_points, match_with_backend
rng = np.random.default_rng(7)
source = rng.uniform(0, 100, (15, 2))
angle = 0.37
rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
target = 1.2 * source @ rotation.T + [31, -14]

# Minimal native call; these arrays go into YOUR existing robust aligner.
result = match_points(source, target, k_neighbors=5, top_s=10)
source_xy, target_xy = result.as_pairs()
print(f"{len(source_xy)} deduplicated proposal pairs; effective k={result.effective_neighbors}")

# Optional common switch: adapt your native Groth/Valdes output to the same
# (source_xy, target_xy) contract and register the real functions here.
# legacy = {"groth": my_groth_adapter, "valdes": my_valdes_adapter}
legacy = {}
BACKEND = "knt"
a, b = match_with_backend(source, target, backend=BACKEND, legacy_backends=legacy)
print("Maximum known-transform proposal residual:", np.linalg.norm(1.2*a@rotation.T+[31,-14]-b, axis=1).max())

# Optional OpenCV, if already present in your environment:
# import cv2
# H, inliers = cv2.findHomography(a, b, cv2.RANSAC, 3.0)
# Check >=4 DISTINCT nondegenerate pairs and inspect inliers/residuals yourself.
# A MatchResult is a correspondence PROPOSAL, not a validated alignment.
