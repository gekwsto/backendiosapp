"""Deterministic pseudo-randomness for anything that must be stable for a
given (user, date) pair — lucky numbers/colors, tie-breaking content
choices — without ever calling `random`. Same seed in, same value out,
forever; that's the whole point (mirrors the iOS app's own
DeterministicHash.swift, which this backend supersedes rather than
duplicates logic with).
"""

FNV_OFFSET_BASIS = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3
MASK_64 = 0xFFFFFFFFFFFFFFFF


def fnv1a(seed: str) -> int:
    hash_value = FNV_OFFSET_BASIS
    for byte in seed.encode("utf-8"):
        hash_value ^= byte
        hash_value = (hash_value * FNV_PRIME) & MASK_64
    return hash_value


def pick_int(seed: str, low: int, high: int) -> int:
    """A deterministic integer in [low, high], inclusive."""
    span = high - low + 1
    return low + (fnv1a(seed) % span)


def pick_from(seed: str, options: list[str]) -> str:
    return options[fnv1a(seed) % len(options)]
