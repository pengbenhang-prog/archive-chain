# Protocol

## 1. Fragment

```
fingerprint = SHA-256( first 64 KiB of file || decimal file size )
```

The fingerprint is computed by the caller. The generator accepts a manifest of
fingerprints and never reads file names, paths or plaintext.

## 2. Chain parameters

For fragment index `i` (1-based):

```
supply       = 21,000,000 * (1 + i mod 7)
reward       = supply / (2000 + i mod 50)
halving      = 210,000 + (i mod 5) * 50,000 blocks
block_time   = 30 + (i mod 29) * 10 seconds
difficulty   = 3 leading zero bytes (12 bits)
```

## 3. Wallet

```
pk_ec  = DER-encoded secp256k1 public key
pk_pq  = ML-DSA-87 public key (2,592 bytes)
body   = SHA-256( pk_ec || pk_pq )[0:24]
check  = SHA-256( body )[0:4]
address = "BQ" || Base58( body || check )
```

Private keys are sealed before touching disk:

```
key   = Argon2id(passphrase || index, salt=16B, t=2, m=32 MiB, p=1, len=32)
vault = AES-256-GCM(key, nonce=12B, plaintext = {ec_priv, pq_priv})
```

Only `salt`, `nonce`, ciphertext and tag are stored. The passphrase file is kept
separate from the vault; either alone is useless.

## 4. Genesis

```
tx        = {type: "GENESIS_ARCHIVE", owner, amount, archive_slice:{hash, size, slice_id}}
tx_hash   = SHA-256( json.dumps(tx, sort_keys=True) )
merkle    = SHA-256( tx_hash )
domain    = "<symbol>-GENESIS-v1"
header    = domain | symbol | prev | merkle | timestamp | difficulty | nonce
block_hash= SHA-256(header)   must start with `difficulty` zero bytes
```

## 5. Signatures

Both signatures cover the 32-byte block hash:

- ECDSA over secp256k1 with SHA-256
- ML-DSA-87 (FIPS 204)

A verifier accepts a block only when both pass. There is no flag, mode or code
path that accepts a single signature.

## 6. Replay protection

Every account carries a monotonic `nonce`; every transaction carries `chain_id`.
A replayed transaction collides on nonce, and a transaction replayed onto another
chain collides on `chain_id`.

## 7. Cross-chain bridge

A bridge transfer burns on the source chain and mints on the target chain. The
rate follows the supply ratio; the fee is 0.3%. Both proof of burn and mint
credential must verify, otherwise the transfer rolls back. Books are never merged.
