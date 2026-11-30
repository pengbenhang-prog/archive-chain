# Samples

The first-day chains are real, but their key material is not published here.

A chain directory contains five files:

| File | Contents | Published? |
|---|---|---|
| `coin.json` | name, symbol, address, supply, genesis hash, fragment hash | yes, on request |
| `wallet_public.json` | address, both public keys | yes, on request |
| `genesis.json` | genesis transaction, Merkle root, PoW nonce, both signatures | yes, on request |
| `vault.json` | Argon2id salt, AES-GCM nonce and ciphertext of the private keys | never |
| `passphrase.txt` | the 20-character unlock passphrase | never |

Publishing a vault together with its passphrase would hand a wallet to the reader.
The structure is documented in `docs/PROTOCOL.md`, and the verifier in
`code/verify_chain.py` reproduces every check from public fields alone.

A sanitized sample (`coin.json`, `wallet_public.json`, `genesis.json`) can be
requested; it contains no private key and no unlock secret.

## Sigils

Each coin has a deterministic sigil derived from its name and symbol: a dark
badge, concentric rings, a hash-driven polygon and a three-letter monogram.
Twelve of them are reproduced as SVG in `samples/icons/` once cleared for release.
