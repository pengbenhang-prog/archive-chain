# ARCHIVE CHAIN

> **One thousand chains. One fingerprint each. Nothing else gets in.**

What if preservation were not a promise, but a proof?

Most archives are kept in someone else's hands. A folder in a cloud drive is a promise that a company will still be there tomorrow. A file uploaded to a public chain is the opposite mistake: the whole world gets a copy. ARCHIVE CHAIN refuses both. The content never leaves its owner. Only a fingerprint does.

## The idea

An archive is cut into fragments. Each fragment is reduced to a single SHA-256 fingerprint — the head of the file plus its exact length. That fingerprint is the seed of a chain.

One fragment. One chain. One coin. One wallet. One genesis block. The chain carries no file name, no path, no plaintext — only the fingerprint, the transactions and sealed key material. Whoever holds the chain can prove that this fragment existed at this moment and has not changed since. They learn nothing else.

A thousand fragments produce a thousand sovereign ledgers. No two share a name, a symbol, an address or a supply curve. They exchange value across a bridge, but they never merge their books.

## What makes it scarce

The scarcity is not manufactured by a supply cap. It comes from the fingerprint.

A fragment has exactly one hash. That hash seeds exactly one genesis block. Copies of a chain are worthless; the fingerprint cannot be re-minted. Scarcity here is structural, not political.

## Security, in four lines

- **Dual signatures, no single path.** Every transaction is signed and verified twice: secp256k1 (ECDSA) and ML-DSA-87 (post-quantum). A client that checks only one curve is an invalid client – there is no configuration flag to disable the second signature.
- **Address = hash of both keys.** `BQ` + Base58( SHA-256(pk_ec ‖ pk_pq)[:24] ‖ checksum ). Algorithms may change; the address system does not.
- **Keys never touch disk in plaintext.** Argon2id (32 MiB, t=2, p=1) derives a 32-byte key; AES-256-GCM seals the private keys under a per-coin random salt and nonce.
- **SHA-256 chain, Merkle root, leading-zero proof-of-work, nonce replay guard.** Each block points to the previous hash; each account tracks a monotonic nonce and each chain carries its own domain tag.

## First-day numbers

| Metric | Value |
|---|---|
| Chains / coins / wallets | 1,000 / 1,000 / 1,000 |
| Generation time | 160 s (8 processes) |
| Full verification | 1,000 passed, 0 failed, 21.9 s |
| Total supply across chains | 84,063,000,000 |
| Network | 10 nodes, ring topology, 3 s gossip |

Nothing in this table is rounded for effect. The verifier compares every chain, not a sample.

## Repository layout

```
whitepaper/   the paper, English
docs/         protocol and network notes
code/         generator, verifier, node ring
data/         genesis manifest and verification report
samples/      one sanitized chain, plus a dozen sigils
```

## Whitepaper

[ARCHIVE-CHAIN-whitepaper-EN.md](whitepaper/ARCHIVE-CHAIN-whitepaper-EN.md)

## Roadmap

1. Anchor the Merkle root of the 1,000 genesis hashes into a public chain as a single OP_RETURN payload.
2. Mint a non-transferable token per chain, metadata pointing at the fingerprint only.
3. Open the ring to a second machine: bind `0.0.0.0`, list the peer, mine together.
4. Ship a wallet UI that signs with both keys and refuses to sign with one.

## A note on risk

This is an experiment in permanence, not an investment product. Keys are sealed, but a lost passphrase is a lost wallet. Do not treat any symbol here as a tradable asset.

## License

MIT. See [LICENSE](LICENSE).
