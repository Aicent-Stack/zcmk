# ZCMK · Dual-Anchor Clearing Record Rules

Status: candidate-local implementation rules for draft-li-rttp-iqa-addressing-04 (Informational, posted 2026-12-20). Direction only — no live deployment, no issued receipt yet. These rules are the submitter's terms and do not become corpus vocabulary, a wire change, or an IETF/IANA status claim.

## 1 · Derived event address

The public event label is derived from two independently published commitment halves, never assigned by the matching engine:

- `h_a = SHA-256(canonical_bytes(left_commitment | nonce_a | epoch))`
- `h_b = SHA-256(canonical_bytes(right_commitment | nonce_b | epoch))`
- `event_id = SHA-256(ASCII(h_a + h_b))` — two 64-character lowercase hex strings concatenated directly, with no separator.

Under section 4.4 of the draft, each of the three anchors derives its own `ROUTE_SHARD` from its own authority; the anchors are bound by the shared `event_id` and by mutual digest embedding, not by identical shards.

## 2 · Three public records

- `B_buy` at `rttp://<event_id>.buyer.zcmk.iqa`, scope `zcmk/buyer/*`: carries `event_id`, `h_a`, `h_b`, `event_binding`, `original_receipt_digest`, `root_epoch`, `lease_expiry`, `mode`, `cred_serial`, `scoped_fp`, `sig`.
- `B_sup` at `rttp://<event_id>.supplier.zcmk.iqa`, scope `zcmk/supplier/*`: symmetric, with reversed binding orientation.
- `C` at `rttp://<event_id>.zcmk.iqa`, scope `zcmk/*`: carries `event_id`, `h_a`, `h_b`, `b_buy_digest`, `b_sup_digest`, `root_epoch`, `lease_expiry`, `mode`, `cred_serial`, `scoped_fp`, `sig`.

Every record is signed by its own scoped key under an Organ Authorization credential (sections 8.2.1 and 8.2.2). `C` is issued by an independent `zcmk/*` clearing key; no key signs outside its declared scope.

## 3 · Scene-side minimal change

A scene receipt participating in a ZCMK anchor carries an optional `event_binding` (`event_id`, `h_a`, `h_b`, `own_half`, `counterparty_half`) signed into its canonical message. Unbound receipts keep their existing shape unchanged. A declared participant with a missing, null, or wrongly typed `event_binding` is refused fail-closed; it never falls back silently to the unbound shape.

## 4 · Offline verification

1. Verify each Organ Authorization credential offline against the root public key; check scope, validity window, and root epoch.
2. Recompute `event_id` from `h_a` and `h_b`; require all three records and both `event_binding` objects to agree on `event_id`, `h_a`, and `h_b`.
3. Verify each record's scoped signature and `scoped_fp`.
4. Verify `C.b_buy_digest` and `C.b_sup_digest` against canonical bytes of `B_buy` and `B_sup`.
5. Verify `B_buy.original_receipt_digest` and `B_sup.original_receipt_digest` against the two original scene receipts, and verify each original receipt's signed `event_binding`.
6. Evaluate `lease_expiry` as a sealed-record instant under section 6.5; no live-lease rejection is applied, and the age of the record is left to the caller's policy.

Any missing required field, null, type error, replacement, or tampering is refused. No transport, discovery, key directory, or registry is defined by this document or by the two URI schemes.

## 5 · Scope boundary

These rules fix "what happened" as recomputable bytes between two parties. Cross-party ordering, revocation-record delivery, refusal-vocabulary equivalence across organs, and dispute resolution remain outside the record layer.
