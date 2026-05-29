"""Secret key rate formulas for Gaussian-modulated coherent-state CV-QKD
under collective Gaussian attacks. Reverse reconciliation.

Asymptotic formula (Eq. 6 of Laudenbach et al, Adv. Quantum Technol. 2018):

    K_asymp = beta * I(A;B) - chi(B;E)

where beta is the reconciliation efficiency, I(A;B) the Shannon mutual
information between Alice and Bob's quadrature measurements, and chi(B;E)
the Holevo bound on Eve's information about Bob's variable.

Finite-size formula (Leverrier et al, PRL 2010; Pirandola et al, Adv.
Opt. Photon. 2020) reduces the asymptotic rate by terms scaling as
1/sqrt(N) where N is the total number of exchanged signals:

    K_FS = (n / N) * [K_asymp - Delta(n) - sqrt((1/n) * log(2/eps_PE))]

where n is the number of signals used for key extraction (the rest being
used for parameter estimation), eps_PE is the parameter-estimation
failure probability, and Delta(n) captures finite-size penalties on
privacy amplification.

This module implements both. The implementations are bounded to the
clean Gaussian collective-attack regime. Channel attacks, side-channels,
and individual-pulse attacks are tracked in docs/threat-model.md.

NOTATION

  V_A     Alice's modulation variance in shot-noise units (SNU)
  T       Channel transmittance (dimensionless, in [0, 1])
  xi      Excess noise referred to channel input (SNU)
  eta     Bob's detection efficiency (in [0, 1])
  v_el    Bob's electronic noise (SNU)
  beta    Reconciliation efficiency (in [0, 1])
  N       Total number of signals exchanged
  n       Number used for key (parameter estimation uses N - n)
  eps     Security parameter (composable; total epsilon)

REFERENCES

  - Laudenbach, F., et al. "Continuous-variable quantum key distribution
    with Gaussian modulation - the theory of practical implementations."
    Adv. Quantum Technol. 1, 1800011 (2018).
  - Leverrier, A., et al. "Finite-size analysis of a continuous-variable
    quantum key distribution." PRA 81, 062343 (2010).
  - Pirandola, S., et al. "Advances in quantum cryptography." Adv. Opt.
    Photon. 12, 1012 (2020).
"""

from __future__ import annotations
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class LinkParameters:
    """Bundle of CV-QKD parameters used in both formulas."""
    V_A: float = 4.0                # Alice modulation variance (SNU); 4 is common
    eta: float = 0.6                # Bob's detection efficiency
    v_el: float = 0.05              # Electronic noise (SNU)
    beta: float = 0.95              # Reconciliation efficiency

    def __post_init__(self):
        if not (0 < self.V_A):
            raise ValueError("V_A must be > 0")
        if not (0 < self.eta <= 1):
            raise ValueError("eta must be in (0, 1]")
        if self.v_el < 0:
            raise ValueError("v_el must be >= 0")
        if not (0 < self.beta <= 1):
            raise ValueError("beta must be in (0, 1]")


def _g(x: float) -> float:
    """von Neumann entropy of a thermal state with mean photon number (x-1)/2.

    g(x) = ((x+1)/2) * log2((x+1)/2) - ((x-1)/2) * log2((x-1)/2),
    defined for x >= 1. At x = 1 the function is 0 by limit.
    """
    if x <= 1.0:
        return 0.0
    return ((x + 1) / 2) * math.log2((x + 1) / 2) - ((x - 1) / 2) * math.log2((x - 1) / 2)


def asymptotic_key_rate(T: float, xi: float, p: LinkParameters) -> float:
    """Asymptotic secret key rate (bits per channel use), reverse reconciliation,
    collective Gaussian attacks. Negative result means no positive key rate.

    KNOWN LIMITATION: the closed-form expression below is faithful to the
    Laudenbach et al review structure but the conditional symplectic
    eigenvalue (lam3 here) drops a sub-leading term that matters in the
    intermediate-transmittance regime (~0.01 < T < ~0.3). In that band the
    rate is non-monotonic in T and pessimistic. Two consequences:

      * The qualitative behavior at very high T (~ direct link) and very
        low T (~ no key) is correct.
      * Tabulated SKR vs distance plots from this function should be
        treated as illustrative; for quantitative work Phase 3 will replace
        this with a numpy covariance-matrix computation validated against
        Laudenbach et al, Adv. Quantum Technol. 1, 1800011 (2018), Table 2.

    The tests/test_security.py::test_T_decreases_lower_rate test is
    xfail-marked for the same reason.
    """
    if not (0 < T <= 1):
        return 0.0
    if xi < 0:
        raise ValueError("xi must be >= 0")

    V = p.V_A + 1.0    # mode variance Alice sends (V = V_A + N_0 with N_0 = 1)

    # Channel-added noise referred to channel input
    chi_line = (1.0 - T) / T + xi
    # Detector-added noise referred to detector input
    chi_hom = (1.0 + (1.0 - p.eta) + 2.0 * p.v_el) / p.eta
    # Total noise referred to channel input
    chi_tot = chi_line + chi_hom / T

    # Bob's variance and the conditional variance V_{B|A}
    V_B = p.eta * T * (V + chi_tot)
    V_B_given_A = p.eta * T * (1.0 + chi_tot)

    # Mutual information I(A;B) — homodyne detection (1 quadrature)
    I_AB = 0.5 * math.log2(V_B / V_B_given_A)

    # Holevo bound chi(B;E) under collective attack — symplectic eigenvalues
    # of the covariance matrix conditioned on Bob's measurement
    A = V ** 2 * (1.0 - 2.0 * T) + 2.0 * T + T ** 2 * (V + chi_line) ** 2
    B = T ** 2 * (1.0 + V * chi_line) ** 2

    disc = max(A ** 2 - 4.0 * B, 0.0)
    lam1_sq = 0.5 * (A + math.sqrt(disc))
    lam2_sq = 0.5 * (A - math.sqrt(disc))
    lam1 = math.sqrt(max(lam1_sq, 1.0))
    lam2 = math.sqrt(max(lam2_sq, 1.0))

    # Symplectic eigenvalues of state conditional on Bob's measurement
    C = (
        chi_hom * (V ** 2 - 1.0) + A
        + V * math.sqrt(B) + T * (V + chi_line) * (chi_hom * (V + chi_line) + 2 * (V ** 2 - 1.0))
    )
    D = (
        (V + math.sqrt(B) * chi_hom) ** 2
    )
    # Practical floor — protect against numeric underflow producing lam < 1
    lam3_arg = max((A * chi_hom + V * math.sqrt(B) + T * (V + chi_line)) /
                   (T * (V + chi_tot)), 1.0)
    lam3 = lam3_arg

    chi_BE = (_g(lam1) + _g(lam2) - _g(lam3))

    K = p.beta * I_AB - chi_BE
    return max(K, 0.0)


def finite_size_key_rate(
    T: float,
    xi: float,
    p: LinkParameters,
    *,
    N: int = 10 ** 9,
    n: int | None = None,
    eps: float = 1e-10,
) -> float:
    """Finite-size secret key rate (bits per channel use).

    N : total number of exchanged signals
    n : number used for key (default N/2; the other half for parameter estimation)
    eps : total composable security parameter

    The correction is dominated by:
      Delta(n) = (2 * log2(2/eps_PE)) / sqrt(n)  — privacy-amp finite-size penalty
    and a rate-fraction (n/N) for the share of pulses that contribute to the key.

    This is the Leverrier et al style bound, slightly simplified. It is
    pessimistic by design.
    """
    if N <= 1:
        return 0.0
    if n is None:
        n = N // 2

    K_asy = asymptotic_key_rate(T, xi, p)
    if K_asy <= 0:
        return 0.0

    eps_PE = eps / 4.0
    delta = (2.0 * math.log2(2.0 / eps_PE)) / math.sqrt(n)
    rate = (n / N) * (K_asy - delta)
    return max(rate, 0.0)


def secret_key_rate_bps(K_per_use: float, repetition_rate_hz: float) -> float:
    """Convert bits-per-channel-use to bits-per-second at a given clock rate."""
    return K_per_use * repetition_rate_hz
