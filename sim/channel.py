"""Fibre channel model for CV-QKD over standard single-mode fibre (SMF-28).

Loss is exponential in distance at the channel transmittance T = 10^(-aL/10)
where a is fibre loss in dB/km. Standard SMF at 1550 nm has a ≈ 0.2 dB/km.

Excess noise xi is the noise above shot noise referred to channel input,
in shot-noise units (SNU). Typical experimental values for CV-QKD with
practical PIC-based transmitters land in the 0.01 - 0.05 SNU range
(Laudenbach et al, Adv. Quantum Technol. 2018).
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class FibreChannel:
    """Parameters for a single fibre span."""
    length_km: float
    loss_db_per_km: float = 0.2          # SMF-28 at 1550 nm
    excess_noise_snu: float = 0.02       # Typical for PIC CV-QKD

    @property
    def transmittance(self) -> float:
        """Channel transmittance T = 10^(-aL/10)."""
        return 10 ** (-self.loss_db_per_km * self.length_km / 10.0)

    @property
    def total_loss_db(self) -> float:
        return self.loss_db_per_km * self.length_km

    def __post_init__(self):
        if self.length_km < 0:
            raise ValueError("length_km must be >= 0")
        if self.loss_db_per_km < 0:
            raise ValueError("loss_db_per_km must be >= 0")
        if self.excess_noise_snu < 0:
            raise ValueError("excess_noise_snu must be >= 0")
