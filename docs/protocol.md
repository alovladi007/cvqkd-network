# Protocol

The protocol stack implemented in this repo, layer by layer, matching the
[portfolio project page](https://alovladi007.github.io/louis-antoine-portfolio/projects/quantum/cvqkd-network-architecture.html).

## L1 — Physical (CV-QKD link)

* **Modulation:** Gaussian-modulated coherent states (GMCS), no
  switching. Heterodyne detection at Bob.
* **Channel model:** SMF-28 fibre at 1550 nm, 0.2 dB/km loss, excess
  noise xi referred to channel input.
* **Implementation:** `sim/channel.py` (channel model), `sim/security.py`
  (asymptotic + finite-size SKR formulas).

## L2 — Sift and reconciliation

Not implemented at the bit level in this repo (the SKR formula returns
the rate, not the raw bits). For production this is **multi-dimensional
reconciliation** with LDPC codes at rate β = 0.95 of Shannon. The
reconciliation efficiency is a parameter to `LinkParameters.beta`.

## L3 — Privacy amplification

Bundled into the SKR formula via the finite-size correction. The
`finite_size_key_rate` function applies the Leverrier 2010 finite-size
penalty for composable security parameter ε.

## L4 — Key management (this repo's main implementation focus)

Implemented in `network/`. Three pieces:

1. **`trusted_node.py`** — single-node key store. Tracks keys per
   `(peer, direction)`. In production this would be HSM-backed.
2. **`backbone.py`** — linear chain of trusted nodes plus end-to-end
   key derivation. The QKD-side end-to-end key is the XOR of all per-hop
   keys, so no single node can derive the end-to-end key.
3. **`hybrid_kdf.py`** — HKDF-SHA256 combining the QKD-side end-to-end
   key with a PQC-side key (ML-KEM-768 in production; opaque 32-byte
   buffer in this repo). Per **NIST SP 800-56C Rev. 2 §4.1**.

The hybrid construction is the headline: a single compromised trusted
node leaks ONE per-hop QKD key (which is then XORed away in the chain
sum) but does NOT leak the PQC-side key, so the end-to-end session
remains computationally secure under the PQC assumption.

## L5 — Application (ETSI GS QKD 014 REST API)

Implemented in `api/etsi_qkd_014.py` as a FastAPI app. Three endpoints,
matching the standard:

* `GET  /api/v1/keys/{slave_SAE_ID}/status` — server capabilities,
  current key count
* `POST /api/v1/keys/{slave_SAE_ID}/enc_keys` — master-side key request
* `POST /api/v1/keys/{slave_SAE_ID}/dec_keys` — slave-side retrieval by
  key_ID

Consumers (IPsec, MACsec, TLS-with-EKMS) talk to this API, so adopting
this stack does not require modifying the cryptographic primitives in
the consumer.

## Sequence diagram

```
Site A (master)              KME chain                Site B (slave)
     |                          |                          |
     |  POST .../enc_keys       |                          |
     | -----------------------> |                          |
     |                          |  (derive e2e key via)    |
     |                          |  (XOR of per-hop QKD)    |
     |                          |  (+ HKDF with PQC)       |
     |                          |                          |
     |  200 {key_ID, key}       |                          |
     | <----------------------- |                          |
     |                          |                          |
     |  share key_ID (out-of-band, classical authenticated)|
     | --------------------------------------------------> |
     |                          |                          |
     |                          |  POST .../dec_keys       |
     |                          | <----------------------- |
     |                          |  {key_IDs: [...]}        |
     |                          |                          |
     |                          |  200 {key_ID, key}       |
     |                          | -----------------------> |
     |                          |                          |
     |  -- both sides now hold same 256-bit key --         |
     | <------------------------------------------------ > |
```
