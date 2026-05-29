#!/usr/bin/env python3
"""Demo: 3-node trusted-backbone end-to-end key derivation.

Sets up a 3-node backbone (Site A -> Hartford -> New Haven -> Site B)
and walks one end-to-end key derivation showing where each per-hop key
lives.
"""

from __future__ import annotations
import secrets
import sys

sys.path.insert(0, ".")

from network.backbone import Backbone
from network.trusted_node import TrustedNode


def main():
    site_a = "siteA-app-01"
    site_b = "siteB-app-01"
    hartford = TrustedNode(name="kme-hartford")
    new_haven = TrustedNode(name="kme-new-haven")

    bb = Backbone(site_a=site_a, site_b=site_b,
                  nodes=[hartford, new_haven])

    # Stand-in for "PQC overlay key" — in production this is the output
    # of an ML-KEM-768 encapsulation handled by the sister project
    # (github.com/alovladi007/pqc-riscv-system).
    pqc_key = secrets.token_bytes(32)

    print("Backbone:", site_a, "->", " -> ".join(n.name for n in bb.nodes),
          "->", site_b)
    print("Hop count:", bb.hop_count)
    print()

    e2e, per_hop = bb.derive_end_to_end_key(pqc_key=pqc_key)

    print("Per-hop QKD keys (NEVER leave the trusted nodes in production):")
    for i, k in enumerate(per_hop):
        print(f"  hop {i}: {k.hex()[:16]}... ({len(k)} bytes)")
    print()

    print("After distribution, the per-node key stores look like:")
    for n in bb.nodes:
        for (peer, direction), keys in n.key_stores.items():
            print(f"  {n.name}: {direction:>8} from/to {peer}: {len(keys)} key(s)")
    print()

    print(f"End-to-end key (hybrid PQC + QKD via HKDF-SHA256):")
    print(f"  {e2e.hex()}")
    print(f"  ({len(e2e)} bytes — ready for AES-256-GCM or similar)")


if __name__ == "__main__":
    main()
