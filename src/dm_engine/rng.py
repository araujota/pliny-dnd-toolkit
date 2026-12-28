"""Deterministic RNG service with named streams.

Design decision D1 (design.md): stdlib random.Random, seeded via
master_seed XOR blake2b(stream_name). No external dependencies.
Reproducibility guarantee: same master seed + same stream name -> same sequence.
"""

from __future__ import annotations

from dm_engine.dice_locks import ObservedStream, group
import hashlib
import random
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DieRoll:
    """Result of rolling a dice expression like '2d6+3'."""

    expression: str
    individual_rolls: tuple[int, ...]
    modifier: int
    total: int


class RNGService:
    """Named-stream deterministic RNG.

    Each stream is a lazily-created random.Random instance seeded from
    master_seed combined with a blake2b hash of the stream name.
    Streams are independent: drawing from one does not affect another.
    """

    def __init__(self, master_seed: int):
        self._master_seed = master_seed
        self._streams: dict[str, random.Random] = {}

    def _derive_seed(self, stream_name: str) -> int:
        """Derive a 32-bit seed from master_seed and stream name."""
        name_hash = int.from_bytes(
            hashlib.blake2b(stream_name.encode("utf-8"), digest_size=8).digest(),
            "big",
        )
        return (self._master_seed ^ name_hash) % (2**32)

    def get_stream(self, stream_name: str) -> random.Random:
        """Get or create the RNG stream for the given name."""
        if stream_name not in self._streams:
            seed = self._derive_seed(stream_name)
            self._streams[stream_name] = ObservedStream(seed, stream_name)
        return self._streams[stream_name]

    def roll(self, stream_name: str, expression: str) -> DieRoll:
        """Roll a dice expression like '2d6+3', '1d20', '4d6kh3' (simplified).

        Supports: NdM+X, NdM-X, NdM where X is an integer modifier.
        Returns DieRoll with individual dice, modifier, and total.
        """
        match = re.match(r"^(\d+)d(\d+)([+-]\d+)?$", expression.strip())
        if not match:
            raise ValueError(f"Invalid dice expression: {expression}")

        num_dice = int(match.group(1))
        die_sides = int(match.group(2))
        modifier = int(match.group(3)) if match.group(3) else 0

        stream = self.get_stream(stream_name)
        rolls = tuple(stream.randint(1, die_sides) for _ in range(num_dice))
        group(stream_name, expression, rolls, modifier)
        total = sum(rolls) + modifier

        return DieRoll(
            expression=expression,
            individual_rolls=rolls,
            modifier=modifier,
            total=total,
        )

    def roll_d20(self, stream_name: str) -> int:
        """Roll a single d20 from the named stream."""
        return self.get_stream(stream_name).randint(1, 20)

    def roll_d20_with_advantage(self, stream_name: str) -> tuple[int, int]:
        """Roll 2d20 for advantage/disadvantage. Returns (roll1, roll2)."""
        stream = self.get_stream(stream_name)
        return (stream.randint(1, 20), stream.randint(1, 20))

    def roll_initiative(self, stream_name: str, combatant_count: int) -> list[int]:
        """Roll initiative for a list of combatants. Returns list of d20 results."""
        stream = self.get_stream(stream_name)
        return [stream.randint(1, 20) for _ in range(combatant_count)]

def damage_terms(dice):
    match=re.fullmatch(r"(\d+)d(\d+)([+-]\d+)?",dice.replace(" ",""))
    if not match: raise ValueError(f"Invalid action dice: {dice}")
    n,sides=int(match[1]),int(match[2])
    if n>40 or sides not in {4,6,8,10,12,20,100}: raise ValueError("Unsupported action dice")
    return n, sides, int(match[3] or 0)
