# CV-QKD Network

Systems-engineering project: scaling a PIC-based continuous-variable QKD
link to a **metropolitan-scale trusted-node backbone** with **hybrid PQC +
QKD key management** per ETSI GS QKD 014.

**Status:** Phase 2 — single-span simulator + multi-hop network model +
ETSI GS QKD 014 REST stub. See the [project page on the portfolio](https://alovladi007.github.io/louis-antoine-portfolio/projects/quantum/cvqkd-network-architecture.html)
for full architecture, topology trade studies, threat model, and roadmap.

---

## What this is

CV-QKD's information-theoretic security holds for the protocol but **not**
automatically for its deployment. The interesting engineering at network
scale lives in:

- **Topology** — point-to-point doesn't reach across a city; trusted-node
  does but expands the trust boundary; MDI-QKD doesn't yet exist as a
  mature CV variant
- **Key management** — combining QKD-derived keys with PQC keys so a
  single compromised trusted node doesn't break end-to-end confidentiality
- **Standards integration** — exposing keys via the standardised ETSI GS
  QKD 014 REST API so existing IPsec / MACsec / TLS stacks can consume them
- **Threat model** — detector calibration attacks, Trojan-horse attacks,
  saturation attacks; the things the security proof doesn't cover
- **Performance budgeting** — finite-size composable security accounting,
  honest secret-key-rate vs distance curves

This repo is the simulation + protocol side. The architecture and trade
studies live on the project page.

## Repo layout

```
cvqkd-network/
├── sim/                   # Single-span CV-QKD link simulator
│   ├── cvqkd_link.py      # GMCS protocol, finite-size SKR
│   ├── channel.py         # Fibre loss + excess-noise model
│   └── security.py        # Asymptotic + finite-size key rate formulas
├── network/               # Multi-hop trusted-node network model
│   ├── trusted_node.py    # Single-node key store + per-hop QKD
│   ├── backbone.py        # End-to-end key derivation across hops
│   └── hybrid_kdf.py      # HKDF combining QKD + PQC overlay keys
├── api/                   # ETSI GS QKD 014 REST API
│   ├── etsi_qkd_014.py    # FastAPI app (get_key, get_key_with_key_ids)
│   └── conformance/       # Test vectors against the standard
├── tests/                 # pytest
├── examples/              # Runnable notebooks / scripts
│   ├── skr_vs_distance.py # Plots SKR vs distance for the simulator
│   └── network_demo.py    # End-to-end key derivation demo
├── docs/                  # Architecture + threat model
│   ├── protocol.md
│   └── threat-model.md
├── requirements.txt
└── .github/workflows/
    └── ci.yml             # pytest + API conformance on every push
```

## Quick start

```bash
python -m pip install -r requirements.txt
pytest tests/ -v

# Plot SKR vs distance using the analytic + finite-size simulator
python examples/skr_vs_distance.py

# Run a 3-node trusted-backbone demo (terminal output only, no GUI)
python examples/network_demo.py

# Start the ETSI GS QKD 014 REST server on port 8000
uvicorn api.etsi_qkd_014:app --reload
# then in another shell:
curl http://localhost:8000/api/v1/keys/dest-app-1/status
curl -X POST http://localhost:8000/api/v1/keys/dest-app-1/enc_keys \
     -H 'Content-Type: application/json' \
     -d '{"number": 1, "size": 256}'
```

## What's done in Phase 2

- [x] Single-span GMCS CV-QKD simulator with realistic fibre loss + excess
      noise model, returning **secret key rate vs distance** under both the
      asymptotic and finite-size composable security bounds
- [x] Multi-hop trusted-node backbone that allocates per-hop keys and
      derives end-to-end keys via HKDF over (k_QKD || k_PQC)
- [x] ETSI GS QKD 014 REST API stub (`get_status`, `get_key`,
      `get_key_with_key_ids`) backed by the network model
- [x] PQC overlay using a placeholder `pq-crystals/kyber`-style interface
      (real Kyber lives in the [sister project](https://github.com/alovladi007/pqc-riscv-system))
- [x] pytest suite covering link physics, KDF correctness, ETSI 014 API
- [x] CI: pytest + API conformance on every push

## What's coming in Phase 3

- [ ] NS-3 model for traffic-driven key consumption (IPsec/MACsec rekey
      profiles)
- [ ] Detector-attack simulation (LO calibration, Trojan-horse,
      saturation) with quantitative impact on SKR
- [ ] Direct integration with the [PQC-on-RISC-V accelerator repo](https://github.com/alovladi007/pqc-riscv-system)
      for the trusted-node hardware
- [ ] Formal protocol property tests with `hypothesis-based-state-machine`

## Standards

| Standard | Role |
| --- | --- |
| [ETSI GS QKD 002](https://www.etsi.org/deliver/etsi_gs/QKD/001_099/002/) | QKD use cases & finite-size security accounting |
| [ETSI GS QKD 014](https://www.etsi.org/deliver/etsi_gs/QKD/001_099/014/) | REST API for key delivery (the API in `api/`) |
| [ETSI GS QKD 015](https://www.etsi.org/deliver/etsi_gs/QKD/001_099/015/) | Control interface for SDN-managed QKD networks |
| [NIST SP 800-56C](https://csrc.nist.gov/publications/detail/sp/800-56c/rev-2/final) | KDF for combining QKD + PQC key material |
| [CNSA 2.0](https://www.nsa.gov/Press-Room/News-Highlights/Article/Article/3148990/) | NSA guidance on PQC migration; frames the hybrid overlay |

## License

[MIT](LICENSE) — see file for full text.

## Related

- [PQC on RISC-V](https://github.com/alovladi007/pqc-riscv-system) — the
  hardware crypto accelerator that backs the trusted-node hardware in this
  network's hybrid PQC + QKD design. The two projects are designed to ship
  together.
- [Portfolio project page](https://alovladi007.github.io/louis-antoine-portfolio/projects/quantum/cvqkd-network-architecture.html) —
  full architecture, trade studies, threat model.
