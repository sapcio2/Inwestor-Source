class RecommendationLevel:
    BUY = "BUY"
    WAIT = "WAIT"
    STOP = "STOP"


def normalize_recommendation_level(
    value,
    *,
    default=RecommendationLevel.WAIT,
):
    normalized = str(value or "").strip().upper()

    known = {
        RecommendationLevel.BUY: RecommendationLevel.BUY,
        RecommendationLevel.WAIT: RecommendationLevel.WAIT,
        RecommendationLevel.STOP: RecommendationLevel.STOP,
    }

    return known.get(normalized, default)
