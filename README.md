# ZCMK.COM — a sealed clearing record for compute settlement

> **Status: LIVE demonstration sample (2026-12-26), not an operated clearing house.** A compute marketplace settles each matched bid between buyer and capacity supplier. ZCMK gives that clearing event deterministic bytes and an offline-verifiable seal, so either side can recheck the settlement without depending on the platform's own ledger. A sealed receipt proves that declared bytes were signed inside a scoped authorization and have not been altered; it does not certify a product, a company, a settlement result, or compliance with any regime.

ZCMK is the **horizontal clearing evidence layer** beside Azuli's horizontal root verification layer, built on the two horizontal pillars:

- **RTTP**, the Resonant Time Transfer Protocol — `rttp://` — [rttp.com](https://rttp.com) — IANA Provisional CRI Scheme Number 27
- **IQA**, Identity Quality Assurance — `iqa://` — [iqa.org](https://iqa.org) — IANA Provisional CRI Scheme Number 28

The combined specification is [`draft-li-rttp-iqa-addressing-04`](https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/) (54 pp., 2026-12-20, TXT sha256 `c2df169d67bf7a0688c5fbd1a2fac852511639f33d2e52b3863536792d678992`), an independent submission under ISE review. It is not an IETF standard, and publication claims no standardization, adoption, certification or joint ownership.

> rttp resolves where & when; iqa states whether — and where the two agree, action begins.

## How the chain binds

- Two independently published commitment halves `h_a` and `h_b` derive `event_id = SHA-256(ASCII(h_a + h_b))` (direct concatenation, no separator). Neither side nor the matching engine can pick the label alone; no discovery, transport, key directory or registry is defined.
- Three public records — `B_buy` (`zcmk/buyer/*`), `B_sup` (`zcmk/supplier/*`) and `C` (`zcmk/*`, signed by the independent clearing key) — bind by a shared `event_id` and mutual canonical digest embedding. Each anchor derives its own §4.4 ROUTE_SHARD from its own authority; no key signs outside its declared scope.
- A scene receipt participating in a ZCMK anchor carries an optional `event_binding` signed into its canonical message. Unbound receipts keep their prior v:3 bytes unchanged; a declared participant with a missing, null or wrongly typed binding is refused fail-closed.
- Verification is offline from public bytes: root-signed credential, derived event label, canonical digest links and signed bindings, with `lease_expiry` evaluated as a §6.5 sealed-record instant. Six example patterns cover compute settlement, hosting, device handover, transfer, repair and service windows.

## Public endpoints

- Site: [https://zcmk.com/](https://zcmk.com/)
- Seal declaration: [https://zcmk.com/seal/](https://zcmk.com/seal/)
- Offline verifier: [https://zcmk.com/seal/verify](https://zcmk.com/seal/verify)
- Organ Authorization credential: [https://zcmk.com/seal/credential.json](https://zcmk.com/seal/credential.json)
- Landings: [https://iqa.org/landings/](https://iqa.org/landings/) · Scenarios: [https://iqa.org/downloads/#scenarios](https://iqa.org/downloads/#scenarios) · Azuli: [https://azuli.com/](https://azuli.com/)

## Current release artifact

[`release/scenario-zcmk-credential-v3-20261226b.tar.gz`](release/scenario-zcmk-credential-v3-20261226b.tar.gz) — 10188 B, sha256 `517a144794e9064177c934551449472e62d36c4a38f77139b06f21310180bf44`; identical to the [published download](https://iqa.org/downloads/files/scenario-zcmk-credential-v3-20261226b.tar.gz) and recorded as entry 331 of [release-attestations.json](https://iqa.org/attestations/release-attestations.json) (`artifact_kind: scenario-credential-v3-release`, `supersedes: credential-structure-v3-20261226`, organ registration `scenario:zcmk@credential-structure-v3-20261226b`).

The package contains only public material: the root-signed authorization credential (`zcmk-2026-12-26-01`, scope `zcmk/*`, `intent_template rttp://*.zcmk.iqa`, root_epoch `2026-12`, root fingerprint `f8374788dde0036a`, seq_alloc `[1,10000]`), the root public key, one real signed clearing anchor with public demonstration inputs, provenance, SHA256SUMS, and the public-material offline verifier and candidate-local rules under [`release/runtime/`](release/runtime/). No private key, live key, signing-host code or confidential material is included.

## Provenance

The repository's earlier 2026 settlement-layer design exploration is preserved verbatim under [`archive/`](archive/) (including [`archive/frozen-genesis.md`](archive/frozen-genesis.md)) and is not claimed or rewritten here. Conformance runs are public and byte-replayable in [`Aicent-Stack/conformance`](https://github.com/Aicent-Stack/conformance) and at [iqa.org/conformance/](https://iqa.org/conformance/). The dated public record is at [iqa.org/brief/](https://iqa.org/brief/).
