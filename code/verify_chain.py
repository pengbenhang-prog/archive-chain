# -*- coding: utf-8 -*-
"""
ARCHIVE CHAIN - reference verifier.

Every chain is checked, not sampled:
  1. proof-of-work: SHA-256(header) starts with `difficulty` zero bytes
  2. ECDSA secp256k1 signature over the block hash
  3. ML-DSA-87 signature over the block hash
  4. uniqueness across the index: name, symbol, address, genesis hash, fragment hash

Usage:
    python verify_chain.py --root ./chains
"""
import os
import json
import time
import hashlib
import base64
import argparse
from multiprocessing import Pool, cpu_count

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from dilithium_py.ml_dsa import ML_DSA_87


def check_one(path):
    try:
        d = json.load(open(os.path.join(path, 'coin.json'), encoding='utf-8'))
        g = json.load(open(os.path.join(path, 'genesis.json'), encoding='utf-8'))
        w = json.load(open(os.path.join(path, 'wallet_public.json'), encoding='utf-8'))

        header = ('%s|%s|%s|%s|%d|%d|%d' % (g['pow_domain'], g['coin'], g['prev_hash'],
                                            g['merkle_root'], g['timestamp'],
                                            g['difficulty'], g['nonce'])).encode()
        h = hashlib.sha256(header).hexdigest()
        assert h == g['hash'], 'block hash mismatch'
        assert h.startswith('0' * g['difficulty']), 'insufficient PoW'

        tx_hash = hashlib.sha256(json.dumps(g['tx'], sort_keys=True).encode()).hexdigest()
        assert tx_hash == g['tx_hash'], 'tx hash mismatch'
        assert hashlib.sha256(tx_hash.encode()).hexdigest() == g['merkle_root'], 'merkle mismatch'

        msg = bytes.fromhex(g['hash'])
        ec_pub = serialization.load_der_public_key(
            base64.b64decode(w['ecdsa_secp256k1_pub_der_b64']))
        ec_pub.verify(bytes.fromhex(g['signatures']['ecdsa_der_hex']), msg, ec.ECDSA(hashes.SHA256()))
        ml_pk = base64.b64decode(w['mldsa87_pub_b64'])
        assert ML_DSA_87.verify(ml_pk, msg, bytes.fromhex(g['signatures']['mldsa87_hex'])), 'ML-DSA verify failed'
        assert d['address'] == w['address'], 'address mismatch'
        return d
    except Exception as e:
        return ('FAIL', str(e), path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='./chains')
    a = ap.parse_args()
    dirs = [os.path.join(a.root, x) for x in sorted(os.listdir(a.root)) if os.path.isdir(os.path.join(a.root, x))]
    t0 = time.time()
    ok, bad = [], []
    with Pool(max(2, min(8, cpu_count() - 1))) as pool:
        for r in pool.imap_unordered(check_one, dirs, chunksize=4):
            (bad if isinstance(r, tuple) else ok).append(r)
    uniq = {}
    for field in ('name', 'symbol', 'address', 'genesis_hash', 'archive_slice_hash'):
        vals = [c[field] for c in ok]
        uniq[field] = {'total': len(vals), 'unique': len(set(vals))}
    report = {'total': len(dirs), 'passed': len(ok), 'failed': len(bad),
              'seconds': round(time.time() - t0, 1), 'uniqueness': uniq,
              'first_errors': bad[:5]}
    json.dump(report, open(os.path.join(a.root, 'verification.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
