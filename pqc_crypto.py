#!/usr/bin/env python3
"""
Elliptic-curve (X25519) + ML-KEM (FIPS 203) helpers for attestation / sealing.

- ML-KEM via liboqs-python when available; clean SHA-256 digest fallback otherwise.
- X25519 via the cryptography package when available; pure-stdlib HMAC seal fallback.

WARNING: Never put wallet seeds or long-term private keys in the guard-proxy,
cli-sandbox, or nano_agent queue. This module is for payload attestation only.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from typing import Any

# Optional ML-KEM (liboqs)
try:
    import oqs  # type: ignore
except ImportError:  # pragma: no cover
    oqs = None

# Optional X25519 (cryptography)
try:
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey,
        X25519PublicKey,
    )
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
except ImportError:  # pragma: no cover
    X25519PrivateKey = None  # type: ignore


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def seal_mlkem(payload: bytes, kem_alg: str = "ML-KEM-768") -> dict[str, Any]:
    """Seal payload with ML-KEM-768 when oqs is present; else digest-only fallback."""
    digest = _sha256_hex(payload)
    if oqs is not None and kem_alg in oqs.get_enabled_kem_mechanisms():
        with oqs.KeyEncapsulation(kem_alg) as kem:
            public_key = kem.generate_keypair()
            ciphertext, shared_secret = kem.encap_secret(public_key)
        tag = hmac.new(shared_secret, payload, hashlib.sha256).hexdigest()
        return {
            "mode": "liboqs-mlkem",
            "algorithm": kem_alg,
            "sha256": digest,
            "hmac_sha256": tag,
            "public_key_bytes": len(public_key),
            "ciphertext_bytes": len(ciphertext),
        }
    return {
        "mode": "digest-only-fallback",
        "algorithm": kem_alg,
        "sha256": digest,
        "note": "install liboqs-python for full ML-KEM",
    }


def seal_x25519(payload: bytes) -> dict[str, Any]:
    """
    Ephemeral X25519 key agreement + HKDF + HMAC over payload.
    Falls back to random-key HMAC if cryptography is not installed.
    """
    digest = _sha256_hex(payload)
    if X25519PrivateKey is not None:
        priv = X25519PrivateKey.generate()
        peer = X25519PrivateKey.generate()  # demo peer; real use supplies remote pubkey
        shared = priv.exchange(peer.public_key())
        key = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"docker-guard-mobile-nano-x25519",
        ).derive(shared)
        tag = hmac.new(key, payload, hashlib.sha256).hexdigest()
        pub_bytes = priv.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return {
            "mode": "x25519-hkdf-hmac",
            "sha256": digest,
            "hmac_sha256": tag,
            "ephemeral_public_key_hex": pub_bytes.hex(),
            "curve": "X25519",
        }
    # stdlib fallback: random key (not forward-secret; attestation only)
    key = secrets.token_bytes(32)
    tag = hmac.new(key, payload, hashlib.sha256).hexdigest()
    return {
        "mode": "stdlib-hmac-fallback",
        "sha256": digest,
        "hmac_sha256": tag,
        "note": "install cryptography for X25519",
    }


def seal_payload(payload: bytes, prefer: str = "mlkem") -> dict[str, Any]:
    """Prefer ML-KEM, else X25519, else digest."""
    if prefer == "x25519":
        return seal_x25519(payload)
    record = seal_mlkem(payload)
    if record.get("mode") == "digest-only-fallback":
        # try elliptic curve path as secondary
        ec = seal_x25519(payload)
        record["x25519_fallback"] = ec
    return record


def write_attestation(path: Path, record: dict[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    import sys
    data = sys.stdin.buffer.read() if not sys.argv[1:] else Path(sys.argv[1]).read_bytes()
    rec = seal_payload(data)
    print(json.dumps(rec, indent=2))
