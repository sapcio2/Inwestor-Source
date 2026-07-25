from __future__ import annotations


class OrderSide:
    BUY = "BUY"
    SELL = "SELL"


def normalize_order_side(value: object, default: str = OrderSide.BUY) -> str:
    normalized = str(value or "").strip().upper()

    aliases = {
        "BUY": OrderSide.BUY,
        "B": OrderSide.BUY,
        "KUP": OrderSide.BUY,
        "KUPNO": OrderSide.BUY,
        "SELL": OrderSide.SELL,
        "S": OrderSide.SELL,
        "SPRZEDAJ": OrderSide.SELL,
        "SPRZEDAŻ": OrderSide.SELL,
        "SPRZEDAZ": OrderSide.SELL,
    }

    return aliases.get(normalized, default)
