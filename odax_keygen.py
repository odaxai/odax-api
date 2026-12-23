#!/usr/bin/env python3
"""OdaxAI API keys: how a key is made, stored and checked. Standard library only.

A key is  odx_  +  256 random bits (URL-safe base64, 43 characters). Only its SHA-256 hash is ever stored. The clear key is
shown once to its owner and cannot be recovered. A server checks a key by hashing what the client sends and comparing the hashes
in constant time. This is the same format the OdaxAI API uses.

    python3 odax_keygen.py            # prints a new key and the record you would store (hash only)
"""
import base64
import hashlib
import hmac
import json
import secrets
import sys
import time

PREFIX = "odx_"


def new_key() -> str:
    return PREFIX + base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def make_record(name: str, scopes=("nibut", "meibography"), rpm=6, daily=100, days=365):
    """(clear key, record to store). Store the record; give the key to its owner once; keep the key nowhere else."""
    key = new_key()
    now = int(time.time())
    return key, {"id": secrets.token_hex(6), "name": name, "hash": hash_key(key), "scopes": list(scopes), "rpm": rpm,
                 "daily": daily, "status": "active", "created": now, "expires": now + days * 86400}


def check(presented: str, record: dict) -> bool:
    if not presented.startswith(PREFIX) or record.get("status") != "active":
        return False
    if record.get("expires") and record["expires"] < time.time():
        return False
    return hmac.compare_digest(hash_key(presented), record["hash"])


if __name__ == "__main__":
    k, rec = make_record(sys.argv[1] if len(sys.argv) > 1 else "example")
    print("key (show once):", k)
    print("record to store:", json.dumps(rec, indent=1))
