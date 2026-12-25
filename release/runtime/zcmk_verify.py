#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""ZCMK dual-anchor offline verifier (wave 2 local master).

Implements the complete dual-anchor shape documented in ZCMK-RULES.md and at
https://iqa.org/downloads/#scenarios as candidate-local rules over
draft-li-rttp-iqa-addressing-04 sections 4.4, 6.5, 8.2.1 and 8.2.2.
Standard library only, no private key material is read or written.
Every required field uses an explicit fail-closed gate: no implicit default
values, no empty-collection fallback, no false-only check, no mode default branch.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ed25519 as E

MODE = 'sealed-record'
COMMON_REQUIRED = ('kind', 'event_id', 'h_a', 'h_b', 'root_epoch',
                   'lease_expiry', 'mode', 'cred_serial', 'scoped_fp', 'sig')
BINDING_REQUIRED = ('event_id', 'h_a', 'h_b', 'own_half', 'counterparty_half')
CRED_REQUIRED = ('kind', 'role', 'root_epoch', 'root_fp', 'scope',
                 'scoped_pub', 'seq_alloc', 'serial', 'v', 'valid_from',
                 'valid_until', 'sig')


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def canonical_sha256(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def require(obj, key):
    if not isinstance(obj, dict):
        raise ValueError('not_object')
    if key not in obj:
        raise ValueError('missing_field:' + key)
    v = obj[key]
    if v is None:
        raise ValueError('null_field:' + key)
    return v


def require_str(obj, key):
    v = require(obj, key)
    if not isinstance(v, str) or len(v) == 0:
        raise ValueError('bad_type:' + key)
    return v


def require_hex(obj, key, hex_len):
    v = require_str(obj, key)
    if len(v) != hex_len:
        raise ValueError('bad_length:' + key)
    try:
        bytes.fromhex(v)
    except ValueError:
        raise ValueError('bad_encoding:' + key)
    return v.lower()


def signing_body(msg):
    body = dict(msg)
    body.pop('sig', None)
    body.pop('address', None)
    return body


def verify_credential(cred, root_pub, expected_scope):
    for k in CRED_REQUIRED:
        require(cred, k)
    pub = bytes.fromhex(require_hex(cred, 'scoped_pub', 64))
    sig = bytes.fromhex(require_hex(cred, 'sig', 128))
    root_fp = E.fingerprint(root_pub)
    root_fp = root_fp.hex() if isinstance(root_fp, bytes) else root_fp
    if root_fp[:16] != require_str(cred, 'root_fp'):
        return False, 'credential_root_fp_mismatch'
    body = dict(cred)
    body.pop('sig', None)
    if not E.verify(root_pub, canonical(body), sig):
        return False, 'credential_root_sig_bad'
    if require_str(cred, 'scope') != expected_scope:
        return False, 'credential_scope_drift'
    return True, pub


def expected_event_id(h_a, h_b):
    return hashlib.sha256((h_a + h_b).encode('ascii')).hexdigest()


def check_event_binding(binding, h_a, h_b, event_id, own_half, counterparty_half):
    for k in BINDING_REQUIRED:
        require_str(binding, k)
    if binding['event_id'] != event_id:
        raise ValueError('binding_event_mismatch')
    if binding['h_a'] != h_a or binding['h_b'] != h_b:
        raise ValueError('binding_halves_mismatch')
    if binding['own_half'] != own_half or binding['counterparty_half'] != counterparty_half:
        raise ValueError('binding_orientation_mismatch')


def verify_member(msg, cred, root_pub, expected_scope, expected_kind, h_a, h_b,
                  event_id, own_half, counterparty_half, require_binding):
    ok, pub_or_why = verify_credential(cred, root_pub, expected_scope)
    if not ok:
        return False, pub_or_why
    pub = pub_or_why
    for k in COMMON_REQUIRED:
        require(msg, k)
    if require_str(msg, 'kind') != expected_kind:
        raise ValueError('kind_mismatch')
    if require_str(msg, 'mode') != MODE:
        raise ValueError('mode_not_sealed_record')
    if require_hex(msg, 'h_a', 64) != h_a or require_hex(msg, 'h_b', 64) != h_b:
        raise ValueError('halves_mismatch')
    if require_hex(msg, 'event_id', 64) != event_id:
        raise ValueError('event_id_mismatch')
    if require_str(msg, 'root_epoch') != require_str(cred, 'root_epoch'):
        raise ValueError('root_epoch_mismatch')
    if require_str(msg, 'lease_expiry') != require_str(cred, 'valid_until'):
        raise ValueError('lease_expiry_mismatch')
    if require_str(msg, 'cred_serial') != require_str(cred, 'serial'):
        raise ValueError('cred_serial_mismatch')
    fp = E.fingerprint(pub)
    fp = fp.hex() if isinstance(fp, bytes) else fp
    if require_str(msg, 'scoped_fp') != fp[:16]:
        raise ValueError('scoped_fp_mismatch')
    if require_binding:
        check_event_binding(require(msg, 'event_binding'), h_a, h_b, event_id,
                            own_half, counterparty_half)
    sig = bytes.fromhex(require_hex(msg, 'sig', 128))
    if not E.verify(pub, canonical(signing_body(msg)), sig):
        return False, 'record_sig_bad'
    return True, 'VERIFIED'


def verify_bundle(bundle, root_pub, creds):
    try:
        b_buy = require(bundle, 'b_buy')
        b_sup = require(bundle, 'b_sup')
        c = require(bundle, 'c')
        original_buy = require(bundle, 'original_buy')
        original_sup = require(bundle, 'original_sup')
        h_a = require_hex(b_buy, 'h_a', 64)
        h_b = require_hex(b_buy, 'h_b', 64)
        event_id = expected_event_id(h_a, h_b)
        if require_hex(b_buy, 'event_id', 64) != event_id:
            return False, 'event_id_derivation_bad'
        if require_hex(b_sup, 'event_id', 64) != event_id or require_hex(c, 'event_id', 64) != event_id:
            return False, 'event_id_three_way_mismatch'
        if require_hex(b_sup, 'h_a', 64) != h_a or require_hex(b_sup, 'h_b', 64) != h_b:
            return False, 'halves_three_way_mismatch'
        if require_hex(c, 'h_a', 64) != h_a or require_hex(c, 'h_b', 64) != h_b:
            return False, 'halves_three_way_mismatch'
        ep = require_str(b_buy, 'root_epoch')
        if require_str(b_sup, 'root_epoch') != ep or require_str(c, 'root_epoch') != ep:
            return False, 'root_epoch_three_way_mismatch'
        le = require_str(b_buy, 'lease_expiry')
        if require_str(b_sup, 'lease_expiry') != le or require_str(c, 'lease_expiry') != le:
            return False, 'lease_expiry_three_way_mismatch'
        checks = [
            (b_buy, creds['buyer'], 'zcmk/buyer/*', 'zcmk-buyer-anchored-record', h_a, h_b, True),
            (b_sup, creds['supplier'], 'zcmk/supplier/*', 'zcmk-supplier-anchored-record', h_b, h_a, True),
            (c, creds['clearing'], 'zcmk/*', 'zcmk-clearing-anchor', None, None, False),
        ]
        for msg, cred, scope, kind, own, counter, require_binding in checks:
            ok, why = verify_member(msg, cred, root_pub, scope, kind, h_a, h_b,
                                    event_id, own, counter, require_binding)
            if not ok:
                return False, why
        if require_hex(c, 'b_buy_digest', 64) != canonical_sha256(signing_body(b_buy)):
            return False, 'b_buy_digest_mismatch'
        if require_hex(c, 'b_sup_digest', 64) != canonical_sha256(signing_body(b_sup)):
            return False, 'b_sup_digest_mismatch'
        ob = require(original_buy, 'event_binding')
        os_ = require(original_sup, 'event_binding')
        check_event_binding(ob, h_a, h_b, event_id, h_a, h_b)
        check_event_binding(os_, h_a, h_b, event_id, h_b, h_a)
        if require_hex(b_buy, 'original_receipt_digest', 64) != canonical_sha256(signing_body(original_buy)):
            return False, 'original_buy_digest_mismatch'
        if require_hex(b_sup, 'original_receipt_digest', 64) != canonical_sha256(signing_body(original_sup)):
            return False, 'original_sup_digest_mismatch'
        return True, 'VERIFIED'
    except ValueError as e:
        return False, str(e)


def _self_test():
    """Ephemeral in-memory keys only; nothing is written to disk."""
    import copy
    root_seed = bytes(range(32))
    root_pub = E.public_key(root_seed)
    root_fp = E.fingerprint(root_pub)
    root_fp = root_fp.hex() if isinstance(root_fp, bytes) else root_fp
    seeds = {'buyer': bytes(range(100, 132)), 'supplier': bytes(range(200, 232)),
             'clearing': bytes(range(50, 82))}
    scopes = {'buyer': 'zcmk/buyer/*', 'supplier': 'zcmk/supplier/*', 'clearing': 'zcmk/*'}
    creds = {}
    for name in ('buyer', 'supplier', 'clearing'):
        pub = E.public_key(seeds[name])
        fp = E.fingerprint(pub)
        fp = fp.hex() if isinstance(fp, bytes) else fp
        cred = {'kind': 'organ-authorization-credential', 'role': 'forge',
                'root_epoch': '2026-12', 'root_fp': root_fp[:16], 'scope': scopes[name],
                'scoped_pub': pub.hex(), 'seq_alloc': [1, 10000],
                'serial': 'zcmk-selftest-' + name + '-01', 'v': 2,
                'valid_from': '2026-12-25T00:00:00Z', 'valid_until': '2027-06-24T00:00:00Z'}
        cred['sig'] = E.sign(root_seed, canonical(cred)).hex()
        creds[name] = cred

    def signed(msg, name):
        m = dict(msg)
        m['cred_serial'] = creds[name]['serial']
        pub = E.public_key(seeds[name])
        fp = E.fingerprint(pub)
        m['scoped_fp'] = (fp.hex() if isinstance(fp, bytes) else fp)[:16]
        m['sig'] = E.sign(seeds[name], canonical(m)).hex()
        return m

    examples = [
        ('compute', 'compute-match-sample'),
        ('cmtn', 'cmtn-host-binding-sample'),
        ('gtiot-g1', 'delivery-event-sample'),
        ('gtiot-g2', 'transfer-event-sample'),
        ('gtiot-g3', 'service-event-sample'),
        ('gtiot-g4', 'compute-match-sample'),
    ]
    pass_n = 0
    fail_n = 0
    for case_name, label in examples:
        h_a = hashlib.sha256(('left-halves-' + label).encode('utf-8')).hexdigest()
        h_b = hashlib.sha256(('right-halves-' + label).encode('utf-8')).hexdigest()
        ev = expected_event_id(h_a, h_b)
        orig_buy = {'kind': 'original-scene-receipt-' + case_name, 'event_binding': {
            'event_id': ev, 'h_a': h_a, 'h_b': h_b, 'own_half': h_a, 'counterparty_half': h_b}}
        orig_sup = {'kind': 'original-scene-receipt-' + case_name, 'event_binding': {
            'event_id': ev, 'h_a': h_a, 'h_b': h_b, 'own_half': h_b, 'counterparty_half': h_a}}
        common = {'event_id': ev, 'h_a': h_a, 'h_b': h_b, 'root_epoch': '2026-12',
                  'lease_expiry': '2027-06-24T00:00:00Z', 'mode': MODE}
        b_buy = signed(dict(common, kind='zcmk-buyer-anchored-record',
                            original_receipt_digest=canonical_sha256(signing_body(orig_buy)),
                            event_binding=dict(orig_buy['event_binding'])), 'buyer')
        b_sup = signed(dict(common, kind='zcmk-supplier-anchored-record',
                            original_receipt_digest=canonical_sha256(signing_body(orig_sup)),
                            event_binding=dict(orig_sup['event_binding'])), 'supplier')
        c = signed(dict(common, kind='zcmk-clearing-anchor',
                        b_buy_digest=canonical_sha256(signing_body(b_buy)),
                        b_sup_digest=canonical_sha256(signing_body(b_sup))), 'clearing')
        bundle = {'b_buy': b_buy, 'b_sup': b_sup, 'c': c,
                  'original_buy': orig_buy, 'original_sup': orig_sup}
        ok, why = verify_bundle(bundle, root_pub, creds)
        if ok:
            pass_n += 1
            print('PASS', case_name, why)
        else:
            fail_n += 1
            print('FAIL', case_name, why)
        if case_name == 'compute':
            negatives = []
            m = copy.deepcopy(bundle); del m['b_buy']['h_a']; negatives.append(('missing_h_a', m))
            m = copy.deepcopy(bundle); m['b_sup']['mode'] = None; negatives.append(('null_mode', m))
            m = copy.deepcopy(bundle); del m['b_buy']['event_binding']; negatives.append(('missing_b_buy_binding', m))
            m = copy.deepcopy(bundle); m['c']['b_buy_digest'] = '0' * 64; negatives.append(('tampered_c', m))
            m = copy.deepcopy(bundle); m['original_sup']['event_binding']['own_half'] = h_a
            negatives.append(('wrong_original_binding', m))
            m = copy.deepcopy(bundle); m['b_buy']['root_epoch'] = '2027-01'; negatives.append(('epoch_mismatch', m))
            m = copy.deepcopy(bundle); m['c']['sig'] = '00' * 64; negatives.append(('bad_sig', m))
            m = copy.deepcopy(bundle); m['b_sup']['event_binding']['counterparty_half'] = h_b
            negatives.append(('wrong_binding_orientation', m))
            for nname, nb in negatives:
                nok, nwhy = verify_bundle(nb, root_pub, creds)
                if not nok:
                    pass_n += 1
                    print('PASS reject', nname, nwhy)
                else:
                    fail_n += 1
                    print('FAIL accepted', nname)
    print('SELFTEST %d / %d PASS, %d FAIL' % (pass_n, pass_n + fail_n, fail_n))
    return 1 if fail_n else 0


if __name__ == '__main__':
    raise SystemExit(_self_test())
