class PortfolioPriority:
    GENERAL = "GENERAL"
    BUY = "BUY"
    WATCH = "WATCH"
    REDUCE = "REDUCE"
    RISK = "RISK"


def normalize_portfolio_priority(
    value,
    *,
    default=PortfolioPriority.GENERAL,
):
    normalized = str(value or "").strip().upper()

    known = {
        PortfolioPriority.GENERAL: PortfolioPriority.GENERAL,
        PortfolioPriority.BUY: PortfolioPriority.BUY,
        PortfolioPriority.WATCH: PortfolioPriority.WATCH,
        PortfolioPriority.REDUCE: PortfolioPriority.REDUCE,
        PortfolioPriority.RISK: PortfolioPriority.RISK,
    }

    return known.get(normalized, default)
