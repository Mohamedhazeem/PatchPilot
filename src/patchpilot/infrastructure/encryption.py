"""Envelope encryption for provider credentials (AES-256-GCM, KMS-held KEK).

Ciphertext + key reference are stored; plaintext never persisted or logged.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class Envelope:
    ciphertext: bytes
    key_ref: str
    nonce: bytes


class CredentialCipher:
    def __init__(self, key_ref: str):
        self._key_ref = key_ref

    def encrypt(self, plaintext: bytes, kek: bytes) -> Envelope:
        if len(kek) != 32:
            raise ValueError("KEK must be 32 bytes (AES-256)")
        nonce = os.urandom(12)
        ct = AESGCM(kek).encrypt(nonce, plaintext, self._key_ref.encode())
        return Envelope(ciphertext=ct, key_ref=self._key_ref, nonce=nonce)

    def decrypt(self, env: Envelope, kek: bytes) -> bytes:
        if len(kek) != 32:
            raise ValueError("KEK must be 32 bytes (AES-256)")
        return AESGCM(kek).decrypt(env.nonce, env.ciphertext, env.key_ref.encode())
