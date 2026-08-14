"""
RFC 8785 (JCS) canonicalization for this repo's two digest constructions.

Stdlib only. This profile forbids floating-point in digest-bearing fields
(amounts are exact decimal strings, never JSON numbers/floats) and requires
ASCII keys and ASCII string content, so `json.dumps(sort_keys=True,
separators=(',',':'), ensure_ascii=False)` is byte-identical to RFC 8785 JCS
for the value subset used here. The guard below makes that precondition
explicit and fails loudly if it's ever violated, instead of silently
producing non-conformant bytes.
"""
import hashlib
import json


def _guard(v):
    if isinstance(v, float):
        raise ValueError("floating-point value in a digest-bearing field (forbidden by this profile)")
    if isinstance(v, bool):
        return
    if isinstance(v, str):
        if not v.isascii():
            raise ValueError(f"non-ASCII string {v!r}: use a real RFC 8785 library for this input")
        return
    if isinstance(v, dict):
        for k, val in v.items():
            if not isinstance(k, str) or not k.isascii():
                raise ValueError("non-ASCII object key")
            _guard(val)
    elif isinstance(v, list):
        for x in v:
            _guard(x)


def jcs(v: dict) -> bytes:
    """RFC 8785 canonical bytes for the guarded value subset."""
    _guard(v)
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest_hex(v: dict) -> str:
    """HEX(SHA-256(JCS(v))) — the single digest construction used for both
    scope_digest and execution_digest."""
    return hashlib.sha256(jcs(v)).hexdigest()
