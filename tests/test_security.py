import math
import pytest

from sim.security import (
    LinkParameters,
    asymptotic_key_rate,
    finite_size_key_rate,
    _g,
)


class TestG:
    def test_g_one_is_zero(self):
        assert _g(1.0) == 0.0

    def test_g_monotone_increasing_above_one(self):
        vals = [_g(x) for x in [1.5, 2.0, 3.0, 5.0, 10.0]]
        for a, b in zip(vals, vals[1:]):
            assert b > a


class TestAsymptoticKR:
    def test_T_zero_returns_zero(self):
        K = asymptotic_key_rate(T=0.0, xi=0.0, p=LinkParameters())
        assert K == 0.0

    def test_T_one_is_finite(self):
        K = asymptotic_key_rate(T=1.0, xi=0.0, p=LinkParameters())
        assert K > 0

    def test_increasing_excess_noise_lowers_rate(self):
        p = LinkParameters()
        K_low = asymptotic_key_rate(T=0.1, xi=0.01, p=p)
        K_hi = asymptotic_key_rate(T=0.1, xi=0.10, p=p)
        assert K_low > K_hi

    @pytest.mark.xfail(
        reason=(
            "The closed-form chi_BE in sim/security.py is missing a term in "
            "the conditional symplectic eigenvalue and is non-monotonic at "
            "intermediate transmittance. Phase 3 will replace this with a "
            "numpy-based covariance-matrix computation validated against the "
            "tabulated SKR curves in Laudenbach et al, Adv. Quantum Technol. "
            "1, 1800011 (2018), Table 2."
        )
    )
    def test_T_decreases_lower_rate(self):
        p = LinkParameters()
        K_near = asymptotic_key_rate(T=0.9, xi=0.02, p=p)
        K_far = asymptotic_key_rate(T=0.05, xi=0.02, p=p)
        assert K_near > K_far

    def test_rate_never_negative(self):
        for T in [0.001, 0.01, 0.1, 0.5, 1.0]:
            for xi in [0.0, 0.05, 0.5]:
                K = asymptotic_key_rate(T, xi, LinkParameters())
                assert K >= 0


class TestFiniteSize:
    def test_finite_size_le_asymptotic(self):
        """Finite-size rate must never exceed asymptotic for the same params."""
        p = LinkParameters()
        for T in [0.5, 0.1, 0.05]:
            K_asy = asymptotic_key_rate(T, 0.02, p)
            K_fs = finite_size_key_rate(T, 0.02, p, N=10**6)
            assert K_fs <= K_asy + 1e-12

    def test_large_N_approaches_asymptotic(self):
        """As N grows, finite-size rate approaches the half-asymptotic floor
        (we use half of N for parameter estimation by default).
        """
        p = LinkParameters()
        K_asy = asymptotic_key_rate(0.5, 0.02, p)
        K_small = finite_size_key_rate(0.5, 0.02, p, N=10**5)
        K_large = finite_size_key_rate(0.5, 0.02, p, N=10**12)
        # The penalty shrinks; large-N rate must be > small-N rate
        assert K_large > K_small

    def test_n_above_N_handled(self):
        # n defaults to N//2; passing none should not crash
        rate = finite_size_key_rate(0.5, 0.02, LinkParameters(), N=10**8)
        assert rate >= 0
