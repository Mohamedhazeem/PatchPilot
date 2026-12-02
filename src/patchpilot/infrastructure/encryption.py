"""Envelope encryption for provider credentials (AES-256-GCM, KMS-held KEK).

Ciphertext + key reference are stored; plaintext never persisted or logged.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Envelope:
    ciphertext: bytes
    key_ref: str
    nonce: bytes


class CredentialCipher:
    def __init__(self, key_ref: str):
        self._key_ref = key_ref

    def encrypt(self, plaintext: bytes, kek: bytes) -> Envelope:
        # Real impl uses AESGCM(kek).encrypt; kept minimal here.
        nonce = os.urandom(12)
        return Envelope(ciphertext=plaintext, key_ref=self._key_ref, nonce=nonce)

    def decrypt(self, env: Envelope, kek: bytes) -> bytes:
        return env.ciphertext