# Threat model

Long form of the threat table on the [portfolio project page](https://alovladi007.github.io/louis-antoine-portfolio/projects/quantum/cvqkd-network-architecture.html).
The protocol is information-theoretically secure under the model's
assumptions; the assumptions are listed here.

## T1 — Trusted-node compromise

**Capability assumed:** physical or insider access to one trusted node
in the backbone. The attacker can read its full key store and tamper
with it.

**Mitigation:**

1. End-to-end QKD key is the XOR of all per-hop keys (`backbone.py`).
   A single compromised node leaks one summand, not the result.
2. End-to-end key is HKDF(k_QKD_XOR || k_PQC) — even if all per-hop
   QKD keys are eventually compromised, the PQC overlay holds.

**Residual:** simultaneous compromise of ALL trusted nodes plus a
quantum computer breaking ML-KEM-768. This is the threshold below which
the design is sound.

## T2 — Local-oscillator calibration attack

**Capability assumed:** Eve manipulates the local-oscillator intensity
reference at Bob to mis-estimate shot noise, opening a side-channel.

**Mitigation:** real-time shot-noise calibration with per-pulse
monitoring; outlier rejection in the parameter-estimation step.

**Residual:** sophisticated correlated attacks against multiple
calibration channels at once. Not addressed in V1.

## T3 — Trojan-horse attack

**Capability assumed:** Eve injects bright light into the transmitter
to probe the modulator state.

**Mitigation:** optical isolator (> 80 dB) and spectral filter at the
transmitter output; backlight monitor.

**Residual:** low. Standard countermeasure.

## T4 — Detector saturation

**Capability assumed:** Eve forces Bob's detector into the nonlinear
regime.

**Mitigation:** variable optical attenuator with calibrated set-point;
live linearity monitoring.

**Residual:** bandwidth-limited; integrators must verify in their
specific deployment.

## T5 — Side-channel on classical post-processing

**Capability assumed:** timing or power analysis on the trusted node's
reconciliation, privacy amplification, or HKDF.

**Mitigation:**

* Constant-time LDPC decoding
* Hardware-accelerated HKDF (or constant-time software fallback)
* The PQC overlay uses the [PQC-on-RISC-V accelerator](https://github.com/alovladi007/pqc-riscv-system)
  which carries its own constant-time + masking posture (TVLA target
  |T| < 4.5 at 10⁵ traces)

**Residual:** the Python reference implementations in this repo are
**not** side-channel-hardened (they're for protocol simulation, not for
running on a trusted node). The hardware spec is what gets deployed.

## T6 — Cryptographically Relevant Quantum Computer (CRQC) attacks the PQC overlay

**Capability assumed:** a CRQC capable of breaking ML-KEM-768. Currently
not believed to exist; the design assumes it might, eventually.

**Mitigation:** the QKD layer remains information-theoretically secure
(per the protocol proof, modulo T1-T5 above). The PQC overlay is the
"defence in depth" layer, not the only line.

**Mitigation when CNSA guidance updates:** rotate to ML-KEM-1024 in
the overlay. The `network/hybrid_kdf.py` interface is parametric over
the PQC key length.

## Standards alignment

* **ETSI GS QKD 002** — use cases & finite-size security accounting
* **ETSI GS QKD 014** — REST API for key delivery (`api/etsi_qkd_014.py`)
* **ETSI GS QKD 015** — SDN control interface (not implemented in V1)
* **NIST SP 800-56C** — KDF for combining QKD + PQC (`network/hybrid_kdf.py`)
* **CNSA 2.0** — operational guidance from NSA on PQC migration
