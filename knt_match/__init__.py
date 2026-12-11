"""K-NT matching add-on, new implementation based on Alqahtani (2016)."""
from .core import (MatchResult, PointMatches, TriangleFeatures, TriangleBudgetError,
                   build_features, describe_triangle, match_points,
                   match_with_backend, score_descriptors)
__version__ = "0.1.0a1"

def get_include():
    """Filesystem include directory after normal wheel/source installation."""
    from pathlib import Path
    return str(Path(__file__).resolve().parent / "include")
