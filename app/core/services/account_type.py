"""
Central definitions of account types.
"""

from __future__ import annotations


class AccountType:
    ORDINARY = "ZWYKŁY"
    IKE = "IKE"


def normalize_account_type(value: str | None) -> str:
    if not value:
        return AccountType.ORDINARY

    normalized = str(value).strip().upper()

    aliases = {
        "ZWYKLY": AccountType.ORDINARY,
        "ZWYKŁY": AccountType.ORDINARY,
        "ORDINARY": AccountType.ORDINARY,
        "IKE": AccountType.IKE,
    }

    return aliases.get(normalized, AccountType.ORDINARY)
