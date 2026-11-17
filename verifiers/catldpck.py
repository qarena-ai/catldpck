"""Board cat-ldpc-k: the same local phase-flip codes, grids and verifier as cat-ldpc, ranked by the number of logical
qubits at the required distance. Maximize k subject to d >= d_min.

The artifact, the validity rules and the exact distance computation are those of catldpc.py (its docstring is the
specification); this board only loads its own instance files (site/instances/catldpck/, the same grids and d_min as
catldpc, except the debug instance) and ranks the verifier's score fields k (more), then n (fewer), then maxdeg
(fewer), then submission. The score also carries d and the efficiency k d / n, which do not rank here.
"""
import catldpc
from common import load_instance


def verify(inst, art, time_budget=None):
    return check(load_instance("catldpck", inst), art, time_budget)


def check(I, art, time_budget=None):
    return catldpc.check(I, art, time_budget)
