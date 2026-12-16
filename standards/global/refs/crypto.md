---
last_reviewed: 2026-12-16
---

# Cryptography

Algorithms, keys, encryption at rest and transport. Randomness and certificate verification are in `SKILL.md`; password hashing is in [auth.md](auth.md).

## Critical — Algorithms and keys

- **Symmetric encryption is AEAD: AES-256-GCM or ChaCha20-Poly1305, and never repeat a nonce or IV under one key.** Never ECB, RC4, DES/3DES, or CBC/CTR without encrypt-then-MAC. Random 96-bit GCM nonces are safe only up to about 2^32 messages per key; past that, use a counter or rotate the key.
- **Hash with SHA-256 or better (or SHA-3) and MAC with HMAC-SHA-256.** Never MD5 or SHA-1 for integrity or signing. Derive keys from other keys with HKDF, and never use a password directly as a key.
- **Never write custom crypto; use a vetted library** (in C, OpenSSL `EVP_*`).
- **Never hardcode keys or keep them in source, plain env vars, or committed config.**
  Store them in a KMS, HSM or secrets manager, or in platform secure storage on devices.
- **Encrypt sensitive fields at the application layer with envelope encryption:** a data key encrypts the field, a key held in a KMS wraps the data key, and the data key is never stored beside its ciphertext. Disk or database TDE protects only against stolen media, not a compromised database account.
- **Have a tested key rotation path before you need it:** store a key ID with each ciphertext so old and new keys coexist.

## Major — Transport and certificates

- **Enforce HTTPS and TLS end to end** (301 redirect from HTTP, HSTS, no hardcoded `http://` URL), and connect to databases and services over TLS 1.2+ with client-side certificate verification, never `sslmode=disable` or `ssl: false`.
- **Validate certificate expiry, the full chain, revocation, and that the hostname matches**, and load certificates from files, a cert store, or a secret manager so they rotate without a redeploy, never from a PEM blob in source.
