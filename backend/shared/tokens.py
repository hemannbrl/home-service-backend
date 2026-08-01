"""Public access token helpers (HSI-37).

Single implementation shared by reports and quotes: generate a long random token,
store only its SHA-256 hash, and hash incoming tokens for lookup.
"""
from __future__ import annotations

import hashlib
import secrets


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
