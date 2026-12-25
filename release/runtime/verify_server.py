#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZCMK public-material offline verifier on German ingress (no private keys).

Verifies the clearing anchor C against the real root public key and the real
zcmk/* Organ Authorization credential, plus the complete three-record structural
chain. B_buy and B_sup are verified for canonical digest and event_binding
consistency; their own scoped authorization is recomputed by their scene-side
verifiers. Standard library only, fail-closed throughout.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ed25519 as E
import zcmk_verify as Z

ROOT_PUB = bytes.fromhex(open(os.path.join(HERE, 'root_pub.hex'), encoding='utf-8').read().strip())
CRED = json.load(open(os.path.join(HERE, 'credential.json'), encoding='utf-8'))
PORT = 8136


def verify_public_bundle(bundle):
    try:
        b_buy = Z.require(bundle, 'b_buy')
        b_sup = Z.require(bundle, 'b_sup')
        c = Z.require(bundle, 'c')
        orig_buy = Z.require(bundle, 'original_buy')
        orig_sup = Z.require(bundle, 'original_sup')
        h_a = Z.require_hex(b_buy, 'h_a', 64)
        h_b = Z.require_hex(b_buy, 'h_b', 64)
        event_id = Z.expected_event_id(h_a, h_b)
        if Z.require_hex(b_buy, 'event_id', 64) != event_id:
            return False, 'event_id_derivation_bad'
        if Z.require_hex(b_sup, 'event_id', 64) != event_id or Z.require_hex(c, 'event_id', 64) != event_id:
            return False, 'event_id_three_way_mismatch'
        if Z.require_hex(b_sup, 'h_a', 64) != h_a or Z.require_hex(b_sup, 'h_b', 64) != h_b:
            return False, 'halves_three_way_mismatch'
        if Z.require_hex(c, 'h_a', 64) != h_a or Z.require_hex(c, 'h_b', 64) != h_b:
            return False, 'halves_three_way_mismatch'
        ep = Z.require_str(b_buy, 'root_epoch')
        le = Z.require_str(b_buy, 'lease_expiry')
        for m in (b_sup, c):
            if Z.require_str(m, 'root_epoch') != ep:
                return False, 'root_epoch_three_way_mismatch'
            if Z.require_str(m, 'lease_expiry') != le:
                return False, 'lease_expiry_three_way_mismatch'
            if Z.require_str(m, 'mode') != Z.MODE:
                return False, 'mode_not_sealed_record'
        if Z.require_str(b_buy, 'mode') != Z.MODE:
            return False, 'mode_not_sealed_record'
        ok, why = Z.verify_member(c, CRED, ROOT_PUB, 'zcmk/*', 'zcmk-clearing-anchor',
                                  h_a, h_b, event_id, None, None, False)
        if not ok:
            return False, why
        Z.check_event_binding(Z.require(orig_buy, 'event_binding'), h_a, h_b, event_id, h_a, h_b)
        Z.check_event_binding(Z.require(orig_sup, 'event_binding'), h_a, h_b, event_id, h_b, h_a)
        Z.check_event_binding(Z.require(b_buy, 'event_binding'), h_a, h_b, event_id, h_a, h_b)
        Z.check_event_binding(Z.require(b_sup, 'event_binding'), h_a, h_b, event_id, h_b, h_a)
        if Z.require_hex(c, 'b_buy_digest', 64) != Z.canonical_sha256(Z.signing_body(b_buy)):
            return False, 'b_buy_digest_mismatch'
        if Z.require_hex(c, 'b_sup_digest', 64) != Z.canonical_sha256(Z.signing_body(b_sup)):
            return False, 'b_sup_digest_mismatch'
        if Z.require_hex(b_buy, 'original_receipt_digest', 64) != Z.canonical_sha256(Z.signing_body(orig_buy)):
            return False, 'original_buy_digest_mismatch'
        if Z.require_hex(b_sup, 'original_receipt_digest', 64) != Z.canonical_sha256(Z.signing_body(orig_sup)):
            return False, 'original_sup_digest_mismatch'
        return True, 'VERIFIED'
    except ValueError as e:
        return False, str(e)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = Z.canonical(obj)
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == '/health':
            return self._send(200, {'ok': True, 'serial': CRED['serial'], 'scope': CRED['scope']})
        self._send(404, {'error': 'not found'})

    def do_POST(self):
        if self.path != '/verify':
            return self._send(404, {'error': 'not found'})
        cl = self.headers.get('Content-Length')
        if cl is None:
            return self._send(400, {'error': 'missing_content_length'})
        try:
            obj = json.loads(self.rfile.read(int(cl)).decode('utf-8'))
            bundle = Z.require(obj, 'bundle')
            ok, why = verify_public_bundle(bundle)
        except (ValueError, Exception) as e:
            return self._send(400, {'ok': False, 'why': 'bad_request:' + str(e)[:80]})
        return self._send(200, {'ok': ok, 'why': why, 'scope': CRED['scope'],
                                'serial': CRED['serial'],
                                'organ_stamp': 'IQA Organ Stamp (delegated)',
                                'seq_alloc': CRED['seq_alloc'],
                                'event_id': bundle['c'].get('event_id'),
                                'seal_seq': bundle['c'].get('seal_seq'),
                                'address': bundle['c'].get('address')})


if __name__ == '__main__':
    print('[zcmk-verify] public-material verifier on 127.0.0.1:%d' % PORT, flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
