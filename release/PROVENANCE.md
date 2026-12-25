# ZCMK public-side scenario release (2026-12-26)

Published under the RTTP & IQA horizontal dual-pillar model:
- rttp:// (CRI 27, IANA Provisional) for derived intent addressing (section 4.4);
- iqa:// (CRI 28, IANA Provisional) for offline-verifiable attestation.

Credential: organ-authorization-credential serial zcmk-2026-12-26-01,
scope zcmk/*, intent_template rttp://*.zcmk.iqa, root_epoch 2026-12,
root fingerprint f8374788dde0036a, root-epoch serial allocation [1,10000].
Credential structure v:3 paired, with an optional event_binding signed into
each participating scene receipt's canonical message (unbound receipts keep
their prior v:3 bytes unchanged).

This package contains only public material: the root-signed authorization
credential, the root public key, the public-material offline verifier, the
candidate-local rules, and one real signed clearing anchor with public
demonstration inputs. No private key, no signing-host code, no live key
material, no confidential data.

A sealed receipt proves that declared bytes were signed inside a scoped
authorization and have not been altered. It does not certify a product, a
company, a settlement result, or compliance with any regime, and makes no
standardization, adoption, certification or joint-ownership claim.
