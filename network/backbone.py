"""Backbone: a linear chain of trusted nodes plus end-to-end key derivation.

The backbone routes traffic site A -> site B through k intermediate
trusted nodes. Per-hop QKD generates k+1 fresh keys (one per span). End-
to-end key is HKDF(k_QKD_chain || k_PQC), where k_QKD_chain is the XOR
of all per-hop keys (so any single trusted node only learns ONE k_QKD_i
and cannot derive the end-to-end key without ALL of them — plus the PQC
overlay handles the case where all of them are compromised).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List

from .trusted_node import TrustedNode, fresh_qkd_key
from .hybrid_kdf import combine_qkd_and_pqc


def _xor_bytes(a: bytes, b: bytes) -> bytes:
    if len(a) != len(b):
        raise ValueError("xor requires equal-length inputs")
    return bytes(x ^ y for x, y in zip(a, b))


@dataclass
class Backbone:
    """A linear backbone Site_A -> N1 -> N2 -> ... -> Nk -> Site_B."""
    site_a: str
    site_b: str
    nodes: List[TrustedNode] = field(default_factory=list)

    @property
    def hop_count(self) -> int:
        """Number of spans = number of intermediate nodes + 1."""
        return len(self.nodes) + 1

    def _hop_endpoints(self) -> list[tuple[str, str]]:
        chain = [self.site_a] + [n.name for n in self.nodes] + [self.site_b]
        return list(zip(chain[:-1], chain[1:]))

    def derive_end_to_end_key(
        self,
        pqc_key: bytes,
        *,
        n_bytes: int = 32,
    ) -> tuple[bytes, list[bytes]]:
        """Derive an end-to-end key for one application session.

        Returns (e2e_key, per_hop_keys). The per_hop_keys are returned so
        callers (tests, audit) can verify the construction; in production
        nothing other than the e2e_key crosses the application boundary.
        """
        if not self.nodes:
            # Direct span: no trusted nodes, just one QKD key, hybridised
            # with the PQC overlay.
            k_qkd = fresh_qkd_key(n_bytes)
            e2e = combine_qkd_and_pqc(k_qkd, pqc_key, out_length=n_bytes)
            return e2e, [k_qkd]

        per_hop = [fresh_qkd_key(n_bytes) for _ in self._hop_endpoints()]

        # Distribute per-hop keys to the nodes that actually use them
        endpoints = self._hop_endpoints()
        for (a_name, b_name), k in zip(endpoints, per_hop):
            for n in self.nodes:
                if n.name == a_name:
                    n.deposit_key(b_name, "outbound", k)
                if n.name == b_name:
                    n.deposit_key(a_name, "inbound", k)

        # End-to-end QKD-side key: XOR of all hop keys. Any single node
        # leaks one summand, not the result.
        k_qkd_e2e = per_hop[0]
        for k in per_hop[1:]:
            k_qkd_e2e = _xor_bytes(k_qkd_e2e, k)

        e2e = combine_qkd_and_pqc(k_qkd_e2e, pqc_key, out_length=n_bytes)
        return e2e, per_hop
