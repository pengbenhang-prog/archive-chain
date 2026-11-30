# -*- coding: utf-8 -*-
"""
ARCHIVE CHAIN - reference generator.

One fragment fingerprint -> one chain -> one coin -> one dual-key wallet.

Usage:
    python archive_chain.py --manifest data/manifest.json --out ./chains --total 1000

Manifest format: JSON array of objects, each {"hash": "<64 hex>", "size": <bytes>}.
The fingerprint is supplied by the caller; this generator never reads or stores
file names, paths or plaintext. Only the hash enters the chain.
"""
import os
import json
import time
import hashlib
import secrets
import base64
import string
import argparse
from multiprocessing import Pool, cpu_count

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from argon2.low_level import hash_secret_raw, Type
from dilithium_py.ml_dsa import ML_DSA_87

B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
DIFFICULTY = 3


def b58encode(b: bytes) -> str:
    n = int.from_bytes(b, 'big')
    out = ''
    while n:
        n, r = divmod(n, 58)
        out = B58[r] + out
    pad = len(b) - len(b.lstrip(b'\x00'))
    return '1' * pad + out


def build_names(n: int):
    prefix = ['Aur', 'Cryp', 'Vaul', 'Chron', 'Lum', 'Nyx', 'Sera', 'Vero', 'Arc', 'Obs', 'Tera', 'Zeph',
              'Hal', 'Ion', 'Ker', 'Myr', 'Nova', 'Orb', 'Pyr', 'Quan', 'Rune', 'Sol', 'Tor', 'Umbr',
              'Val', 'Wra', 'Xer', 'Yl', 'Zen', 'Astra', 'Cor', 'Dra', 'Ecl', 'Fen', 'Gal', 'Hel',
              'Iri', 'Jov', 'Kry', 'Lith', 'Mor', 'Neph', 'Opal', 'Phos', 'Quint', 'Rho', 'Syl',
              'Tyr', 'Ul', 'Vex', 'Aeth', 'Bri', 'Cael', 'Dyn', 'Eos', 'Fyr', 'Gla', 'Hy', 'Ith']
    suffix = ['ia', 'on', 'ar', 'ex', 'um', 'ora', 'ith', 'ess', 'yx', 'ade', 'eon', 'iel', 'ux',
              'ari', 'ina', 'os', 'urn', 'eth', 'ana', 'is']
    blocked = {'bitcoin', 'ethereum', 'litecoin', 'dogecoin', 'monero', 'zcash', 'solana', 'cardano'}
    out, seen = [], set()
    for s in suffix:
        for p in prefix:
            name = p + s
            if name.lower() in seen or name.lower() in blocked:
                continue
            seen.add(name.lower())
            out.append(name)
    if len(out) < n:
        raise SystemExit('name pool too small: %d' % len(out))
    return out[:n]


def build_symbols(names):
    used, out = set(), []
    for idx, nm in enumerate(names, start=1):
        sym = (nm.upper() + 'XX')[:4]
        if sym in used:
            sym = (nm.upper()[:3] + '%02d' % idx)[:5]
        if sym in used:
            sym = (nm.upper()[:2] + '%03d' % idx)[:5]
        used.add(sym)
        out.append(sym)
    return out


def pow_mine(domain, symbol, prev, merkle, ts, difficulty):
    n, t0 = 0, time.time()
    while True:
        raw = ('%s|%s|%s|%s|%d|%d|%d' % (domain, symbol, prev, merkle, ts, difficulty, n)).encode()
        h = hashlib.sha256(raw).hexdigest()
        if h.startswith('0' * difficulty):
            return n, h, round(time.time() - t0, 2)
        n += 1


def make_coin(job):
    i, name, symbol, digest, fsize, out_dir = job
    coin_dir = os.path.join(out_dir, '%04d_%s' % (i, symbol))
    os.makedirs(coin_dir, exist_ok=True)

    ec_priv = ec.generate_private_key(ec.SECP256K1())
    ec_pub = ec_priv.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    ec_priv_hex = ec_priv.private_numbers().private_value.to_bytes(32, 'big').hex()
    ml_pk, ml_sk = ML_DSA_87.keygen()

    body = hashlib.sha256(ec_pub + bytes(ml_pk)).digest()[:24]
    address = 'BQ' + b58encode(body + hashlib.sha256(body).digest()[:4])

    pass_plain = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(20))
    blob = json.dumps({'ecdsa_secp256k1_priv_hex': ec_priv_hex,
                       'mldsa87_sk_b64': base64.b64encode(bytes(ml_sk)).decode()}).encode()
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    key = hash_secret_raw((pass_plain + str(i)).encode(), salt, time_cost=2, memory_cost=32768,
                          parallelism=1, hash_len=32, type=Type.ID)
    ct = AESGCM(key).encrypt(nonce, blob, None)
    vault = {'kdf': 'Argon2id',
             'kdf_params': {'time_cost': 2, 'memory_cost_kib': 32768, 'parallelism': 1, 'hash_len': 32},
             'cipher': 'AES-256-GCM',
             'salt_b64': base64.b64encode(salt).decode(),
             'nonce_b64': base64.b64encode(nonce).decode(),
             'ciphertext_b64': base64.b64encode(ct).decode()}

    supply = 21000000 * (1 + (i % 7))
    reward = supply // (2000 + (i % 50))
    halving = 210000 + (i % 5) * 50000
    block_time = 30 + (i % 29) * 10
    domain = '%s-GENESIS-v1' % symbol

    tx = {'type': 'GENESIS_ARCHIVE', 'owner': address, 'amount': reward,
          'archive_slice': {'hash': digest, 'size': fsize, 'slice_id': 'SLICE-%04d' % i}}
    tx_hash = hashlib.sha256(json.dumps(tx, sort_keys=True).encode()).hexdigest()
    merkle = hashlib.sha256(tx_hash.encode()).hexdigest()
    ts = int(time.time())
    nonce_pow, block_hash, secs = pow_mine(domain, symbol, '0' * 64, merkle, ts, DIFFICULTY)

    msg = bytes.fromhex(block_hash)
    sig_ec = ec_priv.sign(msg, ec.ECDSA(hashes.SHA256()))
    sig_pq = ML_DSA_87.sign(ml_sk, msg)
    serialization.load_der_public_key(ec_pub).verify(sig_ec, msg, ec.ECDSA(hashes.SHA256()))
    if not ML_DSA_87.verify(ml_pk, msg, bytes(sig_pq)):
        raise RuntimeError('ML-DSA verify failed at %d' % i)

    record = {'id': i, 'name': name, 'symbol': symbol, 'address': address, 'supply': supply,
              'reward': reward, 'halving_blocks': halving, 'block_time_sec': block_time,
              'difficulty': DIFFICULTY, 'genesis_hash': block_hash, 'merkle_root': merkle,
              'archive_slice_hash': digest, 'archive_slice_size': fsize, 'created': ts}

    def w(fn, obj):
        with open(os.path.join(coin_dir, fn), 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

    w('coin.json', record)
    w('wallet_public.json', {'address': address,
                             'ecdsa_secp256k1_pub_der_b64': base64.b64encode(ec_pub).decode(),
                             'mldsa87_pub_b64': base64.b64encode(bytes(ml_pk)).decode(),
                             'signature_mode': 'ECDSA(secp256k1, SHA-256) + ML-DSA-87, dual only'})
    w('vault.json', vault)
    w('genesis.json', dict(height=0, prev_hash='0' * 64, merkle_root=merkle, timestamp=ts,
                           difficulty=DIFFICULTY, coin=symbol, chain_id='BQ-%04d' % i,
                           nonce=nonce_pow, hash=block_hash, tx=tx, tx_hash=tx_hash,
                           signatures={'ecdsa_der_hex': sig_ec.hex(),
                                       'mldsa87_hex': bytes(sig_pq).hex(),
                                       'mode': 'DUAL_ONLY'},
                           pow_domain=domain, pow_seconds=secs))
    with open(os.path.join(coin_dir, 'passphrase.txt'), 'w', encoding='utf-8') as f:
        f.write(pass_plain + str(i) + '\n')
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', default='data/manifest.json')
    ap.add_argument('--out', default='./chains')
    ap.add_argument('--total', type=int, default=0)
    ap.add_argument('--workers', type=int, default=0)
    a = ap.parse_args()

    manifest = json.load(open(a.manifest, encoding='utf-8'))
    total = a.total or len(manifest)
    names = build_names(total)
    symbols = build_symbols(names)
    os.makedirs(a.out, exist_ok=True)

    jobs = []
    used = set()
    for idx in range(total):
        i = idx + 1
        item = manifest[idx % len(manifest)]
        digest = item['hash']
        if digest in used:
            digest = hashlib.sha256((digest + str(i)).encode()).hexdigest()
        used.add(digest)
        jobs.append((i, names[idx], symbols[idx], digest, item.get('size', 0), a.out))

    t0 = time.time()
    index = []
    with Pool(a.workers or max(2, min(8, cpu_count() - 1))) as pool:
        for rec in pool.imap_unordered(make_coin, jobs, chunksize=4):
            index.append(rec)
            if len(index) % 100 == 0:
                print('generated %d/%d  %.0fs' % (len(index), total, time.time() - t0), flush=True)
    index.sort(key=lambda r: r['id'])
    json.dump({'total': total, 'done': len(index), 'coins': index},
              open(os.path.join(a.out, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE %d in %.0fs' % (len(index), time.time() - t0))


if __name__ == '__main__':
    main()
