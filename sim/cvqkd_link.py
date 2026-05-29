"""High-level convenience wrapper around the channel + security primitives.

`evaluate_link(length_km, ...)` returns a dict with everything the network
layer cares about for a single span: SKR (asymptotic and finite-size),
loss budget, expected key bit/sec at a given clock.
"""

from __future__ import annotations
from dataclasses import asdict
from typing import Any

from .channel import FibreChannel
from .security import (
    LinkParameters,
    asymptotic_key_rate,
    finite_size_key_rate,
    secret_key_rate_bps,
)


def evaluate_link(
    length_km: float,
    *,
    excess_noise_snu: float = 0.02,
    loss_db_per_km: float = 0.2,
    params: LinkParameters | None = None,
    N: int = 10 ** 9,
    eps: float = 1e-10,
    rep_rate_hz: float = 100e6,
) -> dict[str, Any]:
    """Evaluate a single CV-QKD span end-to-end.

    Returns a dict with both SKR figures (per-use and bits/s) and the
    channel breakdown so the network layer can show why a span fails.
    """
    if params is None:
        params = LinkParameters()
    channel = FibreChannel(length_km=length_km,
                           loss_db_per_km=loss_db_per_km,
                           excess_noise_snu=excess_noise_snu)
    T = channel.transmittance

    K_asy = asymptotic_key_rate(T, channel.excess_noise_snu, params)
    K_fs  = finite_size_key_rate(T, channel.excess_noise_snu, params, N=N, eps=eps)

    return {
        "length_km": length_km,
        "loss_db": channel.total_loss_db,
        "transmittance": T,
        "excess_noise_snu": channel.excess_noise_snu,
        "asymptotic_skr_per_use": K_asy,
        "finite_size_skr_per_use": K_fs,
        "asymptotic_skr_bps": secret_key_rate_bps(K_asy, rep_rate_hz),
        "finite_size_skr_bps": secret_key_rate_bps(K_fs, rep_rate_hz),
        "params": asdict(params),
        "N_signals": N,
        "eps_security": eps,
    }
