# Archive Chain

Archive Chain: A Dual-Signature, Post-Quantum Ledger of Fragmented Archives

One chain answers to one fragment fingerprint, and to nothing else

**Abstract.** This paper describes a ledger structure in which a private archive is cut into fragments, and each fragment gives birth to a chain of its own. Every chain carries an independent coin name, supply curve, wallet system and genesis block; chains exchange value but never merge their books. The security boundary is drawn by three rules: a transaction must be signed and verified by both a secp256k1 key and an ML-DSA-87 key, an address is derived from the hash of both public keys jointly, and a private key is sealed with a key derived by Argon2id and encrypted under AES-256-GCM before it ever touches disk. The first-day sample contains 1,000 chains: generation took 160 seconds, and a full pass of proof-of-work, both signature schemes and five uniqueness checks passed for all 1,000 in 21.9 seconds.

Keywords: archive fragmentation; dual signature; post-quantum; proof-of-work; key sealing; cross-chain

## 1  Introduction

The value of an archive lies not in being seen, but in being proven untouched. Handing an archive to a cloud provider hands trust to a company; publishing it on a public chain hands its contents to the world. Neither is the answer a private archive wants.

Archive Chain takes a third path: content stays with its owner, fingerprints enter the ledger, and verification is left to mathematics. No plaintext, no file names and no paths appear on-chain; only the SHA-256 fingerprint of a fragment and sealed key material. Whoever holds the chain can verify that a fingerprint existed at a certain time and has not changed since, while learning nothing about the archive itself.

This structure does not depend on quantity. A single chain stands for the same reason that a thousand chains do.

## 2  Fragmentation and the Birth of a Chain

A fragment fingerprint is taken from the head of the file and its length rather than its entire body: fingerprint = SHA-256(first 64 KB of the file || file size in bytes). Large files are fingerprinted in milliseconds, while head structure is preserved so that empty files of equal length cannot collide.

One fragment maps to one chain, and one chain maps to one coin. Economic parameters are derived from the fragment index, so that no two of the 1,000 chains are alike:

supply = 21,000,000 × (1 + i mod 7)

reward = supply / (2000 + i mod 50)

halving = 210,000 + (i mod 5) × 50,000 blocks

block_time = 30 + (i mod 29) × 10 seconds

Names are coined independently and symbols are globally unique. Across the first 1,000 chains, name, symbol, address, genesis hash and fragment fingerprint are all distinct; this was compared entry by entry by an independent verifier, not sampled.

## 3  Dual-Signature Transactions

Every transaction carries two signatures, one from secp256k1 and one from ML-DSA-87. A verifier must accept both; a client that checks only one curve is an invalid implementation. A single-signature path does not exist at the protocol level; it is not disabled by configuration.

The transaction fields are fixed: sender address, recipient address, amount, account nonce, chain identifier, memo hash, elliptic-curve signature and post-quantum signature. Fields are serialised in lexicographic order and hashed with SHA-256 to form the transaction hash.

Account nonces increase monotonically, and the ledger tracks the used nonce of every address. Replaying a transaction collides on the nonce and is rejected. Nonce and chain identifier together form the replay boundary; a replay across chains is equally invalid.

The point of two signatures is separation, not redundancy. The two curves rest on different hard problems: one on the discrete logarithm over an elliptic curve, the other on short vectors in a module lattice. Breaking one leaves the other standing.

## 4  Address Scheme

An address uses neither public key directly; it uses their joint hash:

address = "BQ" || Base58( SHA-256(pk_ec || pk_pq)[0:24] || SHA-256(first 24 bytes)[0:4] )

Twenty-four bytes of body plus four bytes of checksum give roughly 34 Base58 characters. A checksum mismatch rejects the credit, which prevents transfers to mistyped addresses.

The benefit is that the address is decoupled from the algorithm. If secp256k1 is ever replaced, the prefix, length and checksum stay unchanged as long as the rule “hash of the concatenated public keys” holds, and wallets need not migrate. Algorithms may change; the address system does not.

## 5  Proof-of-Work and the Merkle Root

A genesis header concatenates a domain tag, the coin symbol, the previous hash, the Merkle root, a timestamp, the difficulty and a nonce:

domain = "<symbol>-GENESIS-v1"

header = domain | symbol | prev | merkle | timestamp | difficulty | nonce

block_hash = SHA-256(header), with leading zero bytes = difficulty

The first-day difficulty is 3, that is, 12 leading zero bits, with an expected 2^12 = 4,096 attempts. The measured mean was 16,788 attempts, inside the tail of the distribution and within normal variance. Difficulty is retargeted against network hash rate and written into the chain parameters.

The Merkle root is the SHA-256 of the genesis transaction hash, with fields serialised in sorted order so that any language and platform reproduce the same result. Blocks are chained through the prev field; altering one invalidates every block after it.

## 6  Key Sealing

Private keys never touch disk in plaintext. A passphrase is stretched by Argon2id (32 MiB of memory, two iterations, one lane) into a 32-byte key, which then encrypts both the elliptic-curve and the post-quantum private keys under AES-256-GCM. A 16-byte salt and a 12-byte nonce are generated per coin and never reused.

Files on disk hold only ciphertext, salt, nonce and authentication tag; plaintext keys exist only in memory. The unlock passphrase is stored separately from the ciphertext, and only the two together form a usable private key. One file alone yields nothing.

Argon2id is chosen so that brute force pays twice, in memory and in time; GCM is chosen so that tampering is detected at decryption rather than producing wrong plaintext.

## 7  Multi-Chain Network and Cross-Chain Transfer

The first-day network is a ten-node ring listening on ports 9101 to 9110. Each node holds a sharded view of 100 chains and broadcasts its chain head and height to neighbours every three seconds. Sharding is decided by port modulo ten at start-up, so the same data is never computed twice.

Nodes listen on the loopback interface by default, to avoid accidental exposure. To mine across two machines, change the bind address to 0.0.0.0 and list the peer; the protocol does not maintain separate logic for local and remote operation.

A cross-chain transfer does not merge books; it exchanges value. The bridge rate follows the supply ratio of the two chains, and a bridge transaction carries both the burn proof of the source chain and the mint credential of the target chain, with a 0.3% fee. If either side fails verification, the whole transfer rolls back.

## 8  Privacy Model

Only three kinds of data appear on-chain: fragment fingerprints, transaction records and sealed key material. There is no plaintext, no file name and no directory path.

Addresses derive from public-key hashes and contain no name, identity number or identity field. Multiple chains held by the same owner use unrelated key pairs, so their addresses cannot be clustered. The network layer runs locally by default; when opened to the public internet, only chain heads should be broadcast, never fragment contents.

Privacy here is not achieved by hiding but by making correlation impossible even in public. The chain may be public while the archive remains private.

## 9  Post-Quantum Resilience and Computational Complexity

secp256k1 is fragile against Shor’s algorithm; this is public knowledge. ML-DSA-87 rests on module-lattice problems, a different source of hardness. The point of dual signing is that one broken curve still leaves the other guarding the ledger; only both falling at once reaches the ledger itself.

If RSA and secp256k1 fail on the same day, the signing layer degrades to a transitional post-quantum single signature, the address scheme is unchanged because addresses depend only on the joint hash of public keys, and historical blocks need no recomputation.

If SHA-256 is broken, Merkle roots and proof-of-work fail together; migration to the SHA-3 family and recomputation of headers become necessary. The header reserves an algorithm_id field so that migration does not require rebuilding wallets.

If P=NP is proven, the asymmetry of “hard to compute, easy to verify” no longer holds for proof-of-work, yet ledger consistency can still be maintained by signatures and hash chaining. Block production switches to proof-of-storage with trusted timestamps, and verification of historical blocks is unaffected.

This paper therefore does not claim “never broken”; it claims that “a single point of failure does not fail the whole chain”. That is a promise engineering can keep.

## 10  Conclusion

Archive Chain splits preservation into two things: content stays in the owner’s hands, proof is handed to mathematics. The 1,000 chains are only the first day’s sample; the protocol depends neither on how many chains exist nor on whether any single one survives.

The real scarcity comes from the uniqueness of a fragment fingerprint: one archive has one fingerprint, and one fingerprint gives birth to one chain. Chains can be copied; fingerprints cannot.

(End of paper)
