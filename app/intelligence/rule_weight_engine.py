"""
Rule Weight Engine
==================

Centralne, jawne wagi wpływu reguł na Readiness Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Mapping


DEFAULT_RULE_WEIGHTS: dict[str, float] = {
    "Cash": 0.5,
    "Risk": 0.8,
    "Events": 0.4,
    "Orders": 0.5,
    "Decisions": 0.5,
}


@dataclass(frozen=True, slots=True)
class RuleImpact:
    rule_name: str
    raw_score: int
    weight: float
    weighted_score: int


class RuleWeightEngine:
    def __init__(self, weights: Mapping[str, float] | None = None) -> None:
        merged = dict(DEFAULT_RULE_WEIGHTS)
        if weights:
            merged.update(weights)
        self._weights = {
            str(name): self._validate_weight(name, value)
            for name, value in merged.items()
        }

    @staticmethod
    def _validate_weight(name: str, value: float) -> float:
        weight = float(value)
        if not 0.0 <= weight <= 2.0:
            raise ValueError(
                f"Waga reguły {name!r} musi mieścić się w zakresie 0.0-2.0."
            )
        return weight

    @staticmethod
    def _round_score(value: float) -> int:
        return int(
            Decimal(str(value)).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )

    def weight_for(self, rule_name: str) -> float:
        return self._weights.get(str(rule_name), 1.0)

    def apply(self, rule_name: str, raw_score: int) -> RuleImpact:
        raw = int(raw_score)
        weight = self.weight_for(rule_name)
        return RuleImpact(
            rule_name=str(rule_name),
            raw_score=raw,
            weight=weight,
            weighted_score=self._round_score(raw * weight),
        )


rule_weight_engine = RuleWeightEngine()
