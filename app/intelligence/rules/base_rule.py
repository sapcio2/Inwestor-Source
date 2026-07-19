"""
Bazowa klasa reguł Central Decision Engine.
"""

from dataclasses import dataclass, field


@dataclass(slots=True)
class RuleResult:
    score: int = 0

    reasons: list[str] = field(default_factory=list)

    warnings: list[str] = field(default_factory=list)


class BaseRule:
    """
    Wszystkie reguły dziedziczą po tej klasie.
    """

    name = "Base Rule"

    def evaluate(self):
        raise NotImplementedError
