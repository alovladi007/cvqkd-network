"""Single trusted node: receives QKD keys on its inbound span, sends keys
on its outbound span, and exposes a small key-store interface to the
backbone above.

A real trusted node would have HSM-backed key storage, audit logging, and
formal attestation. This model keeps the abstractions visible without
pretending to be production code.
"""

from __future__ import annotations
import secrets
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class TrustedNode:
    """In-memory model of a CV-QKD trusted node.

    `name` is a human-readable identifier ("Hartford", "New Haven", ...).
    `key_stores` maps (peer_name, direction) to a list of available keys,
    one entry per get_key call's worth.
    """
    name: str
    key_stores: Dict[tuple, list[bytes]] = field(default_factory=dict)

    def deposit_key(self, peer: str, direction: str, key: bytes) -> None:
        """Called by the per-hop QKD process when it produces a new key."""
        if direction not in ("inbound", "outbound"):
            raise ValueError("direction must be 'inbound' or 'outbound'")
        self.key_stores.setdefault((peer, direction), []).append(key)

    def consume_key(self, peer: str, direction: str) -> bytes:
        """Pull one key off the store. Raises if none available."""
        store = self.key_stores.get((peer, direction))
        if not store:
            raise RuntimeError(
                f"No {direction} key available from peer {peer!r} at node {self.name!r}"
            )
        return store.pop(0)

    def keys_available(self, peer: str, direction: str) -> int:
        return len(self.key_stores.get((peer, direction), []))


def fresh_qkd_key(n_bytes: int = 32) -> bytes:
    """Stand-in for a real CV-QKD round producing a key of n_bytes.

    The single-span simulator in sim/ produces a bits-per-channel-use rate;
    upstream code drives this function at the rate the simulator predicts.
    """
    return secrets.token_bytes(n_bytes)
