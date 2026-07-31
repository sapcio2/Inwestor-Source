"""
Watchlist Intelligence
======================

Centralny silnik oceny atrakcyjności spółek znajdujących się
na Watchliście Inwestora 4.0.

Silnik łączy istniejące dane:
- poziomy zakupowe i sygnał Watchlisty,
- wycenę,
- potencjał wzrostu,
- pewność wyceny,
- wynik skanera technicznego.

Nie zapisuje danych w bazie i nie podejmuje automatycznie decyzji.
Zwraca uporządkowany, typowany wynik dla warstwy serwisowej i UI.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.core.instrument_identity import instrument_key
from app.core.services.scanner_service import (
    ScannerSnapshot,
    scanner_service,
)

if TYPE_CHECKING:
    from app.core.services.watchlist_service import WatchlistItem


@dataclass(slots=True)
class WatchlistInsight:
    """Wynik analizy jednej pozycji Watchlisty."""

    ticker: str
    name: str

    score: int
    confidence: int

    action: str
    priority: str

    signal: str
    technical_score: int | None
    valuation_rating: str

    margin_of_safety_pct: float | None
    upside_pct: float | None

    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class WatchlistRanking:
    """Ranking wszystkich przeanalizowanych pozycji Watchlisty."""

    insights: list[WatchlistInsight]
    best_opportunity: WatchlistInsight | None
    strongest_signal: WatchlistInsight | None
    average_score: int


class WatchlistIntelligence:
    """Buduje ocenę AI Score 0–100 dla Watchlisty."""

    def analyze_item(
        self,
        item: WatchlistItem,
        *,
        scan: ScannerSnapshot | None = None,
    ) -> WatchlistInsight:
        """Analizuje pojedynczą pozycję Watchlisty."""

        reasons: list[str] = []
        warnings: list[str] = []

        score = 0
        score += self._score_margin(
            item.margin_of_safety_pct,
            reasons,
            warnings,
        )
        score += self._score_upside(
            item.upside_pct,
            reasons,
            warnings,
        )
        score += self._score_rating(
            item.valuation_rating,
            reasons,
        )
        score += self._score_technical(
            scan,
            reasons,
            warnings,
        )
        score += self._score_signal(
            item.signal,
            reasons,
            warnings,
        )

        confidence = self._build_confidence(
            item=item,
            scan=scan,
        )

        score = max(0, min(100, round(score)))

        return WatchlistInsight(
            ticker=item.ticker.strip().upper(),
            name=item.name,
            score=score,
            confidence=confidence,
            action=self._build_action(
                score=score,
                signal=item.signal,
            ),
            priority=self._build_priority(score),
            signal=item.signal,
            technical_score=(
                scan.technical_score
                if scan is not None
                else None
            ),
            valuation_rating=item.valuation_rating,
            margin_of_safety_pct=item.margin_of_safety_pct,
            upside_pct=item.upside_pct,
            reasons=reasons,
            warnings=warnings,
        )

    def rank_items(
        self,
        items: Sequence[WatchlistItem],
        *,
        scans: Mapping[str, ScannerSnapshot] | None = None,
    ) -> WatchlistRanking:
        """
        Analizuje wiele pozycji i buduje ranking.

        Gdy skany nie zostały przekazane, pobiera je jednym zapytaniem
        przez ScannerService.
        """

        if scans is None:
            scans = scanner_service.get_scans_by_identity(
                (
                    item.market,
                    item.ticker,
                )
                for item in items
            )

        normalized_scans = {
            str(key).strip().upper(): scan
            for key, scan in scans.items()
        }

        insights = []

        for item in items:
            ticker = item.ticker.strip().upper()
            identity = instrument_key(
                ticker,
                item.market,
            )
            scan = normalized_scans.get(
                identity,
                normalized_scans.get(ticker),
            )

            insights.append(
                self.analyze_item(
                    item,
                    scan=scan,
                )
            )

        insights.sort(
            key=lambda insight: (
                insight.score,
                insight.confidence,
                self._signal_priority(insight.signal),
                insight.ticker,
            ),
            reverse=True,
        )

        if not insights:
            return WatchlistRanking(
                insights=[],
                best_opportunity=None,
                strongest_signal=None,
                average_score=0,
            )

        strongest_signal = max(
            insights,
            key=lambda insight: (
                self._signal_priority(insight.signal),
                insight.score,
                insight.confidence,
            ),
        )

        return WatchlistRanking(
            insights=insights,
            best_opportunity=insights[0],
            strongest_signal=strongest_signal,
            average_score=round(
                sum(item.score for item in insights)
                / len(insights)
            ),
        )

    @staticmethod
    def _score_margin(
        value: float | None,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """Ocenia margines bezpieczeństwa w zakresie 0–25 pkt."""

        if value is None:
            warnings.append("Brak aktualnej wartości Margin of Safety.")
            return 0

        if value >= 30:
            reasons.append("Bardzo wysoki margines bezpieczeństwa.")
            return 25

        if value >= 20:
            reasons.append("Wysoki margines bezpieczeństwa.")
            return 21

        if value >= 10:
            reasons.append("Dodatni margines bezpieczeństwa.")
            return 16

        if value >= 0:
            reasons.append("Niewielki dodatni margines bezpieczeństwa.")
            return 10

        if value >= -10:
            warnings.append("Wycena nie daje marginesu bezpieczeństwa.")
            return 4

        warnings.append("Spółka jest wyceniana wyraźnie powyżej wartości godziwej.")
        return 0

    @staticmethod
    def _score_upside(
        value: float | None,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """Ocenia potencjał wzrostu w zakresie 0–15 pkt."""

        if value is None:
            warnings.append("Brak oszacowanego potencjału wzrostu.")
            return 0

        if value >= 30:
            reasons.append("Bardzo wysoki potencjał wzrostu.")
            return 15

        if value >= 20:
            reasons.append("Wysoki potencjał wzrostu.")
            return 12

        if value >= 10:
            reasons.append("Dodatni potencjał wzrostu.")
            return 9

        if value >= 0:
            return 5

        warnings.append("Potencjał wzrostu jest ujemny.")
        return 0

    @staticmethod
    def _score_rating(
        rating: str,
        reasons: list[str],
    ) -> int:
        """Ocenia rating wyceny w zakresie 0–10 pkt."""

        normalized = str(rating or "").strip().upper()

        rating_scores = {
            "STRONG BUY": 10,
            "BARDZO ATRAKCYJNA": 10,
            "UNDERVALUED": 9,
            "ATRAKCYJNA": 9,
            "BUY": 8,
            "KUP": 8,
            "FAIR": 5,
            "NEUTRAL": 5,
            "GODZIWA": 5,
            "HOLD": 4,
            "TRZYMAJ": 4,
            "OVERVALUED": 0,
            "DROGA": 0,
            "SELL": 0,
            "SPRZEDAJ": 0,
        }

        score = rating_scores.get(normalized, 0)

        if score >= 8:
            reasons.append("Pozytywny rating wyceny.")

        return score

    @staticmethod
    def _score_technical(
        scan: ScannerSnapshot | None,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """Ocenia wynik skanera technicznego w zakresie 0–20 pkt."""

        if scan is None:
            warnings.append("Brak aktualnego wyniku skanera.")
            return 0

        technical_score = max(
            0,
            min(100, int(scan.technical_score)),
        )
        points = round(technical_score * 0.20)

        if technical_score >= 75:
            reasons.append("Mocny obraz techniczny.")
        elif technical_score < 40:
            warnings.append("Słaby obraz techniczny.")

        return points

    @staticmethod
    def _score_signal(
        signal: str,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """Ocenia bieżący sygnał Watchlisty w zakresie 0–20 pkt."""

        normalized = str(signal or "").strip().upper()

        signal_scores = {
            "KUP 3": 20,
            "KUP 2": 18,
            "KUP 1": 16,
            "BLISKO ZAKUPU": 12,
            "CZEKAJ": 5,
            "REDUKUJ": 0,
            "STOP / WERYFIKUJ": 0,
            "BRAK KURSU": 0,
        }

        score = signal_scores.get(normalized, 0)

        if normalized.startswith("KUP"):
            reasons.append(f"Aktywny sygnał {normalized}.")
        elif normalized == "BLISKO ZAKUPU":
            reasons.append("Kurs znajduje się blisko poziomu zakupu.")
        elif normalized in {"REDUKUJ", "STOP / WERYFIKUJ"}:
            warnings.append(f"Sygnał ostrzegawczy: {normalized}.")
        elif normalized == "BRAK KURSU":
            warnings.append("Brak aktualnego kursu.")

        return score

    @staticmethod
    def _build_confidence(
        *,
        item: WatchlistItem,
        scan: ScannerSnapshot | None,
    ) -> int:
        """Buduje ocenę kompletności i wiarygodności danych 0–100."""

        components: list[int] = []

        if item.valuation_confidence is not None:
            components.append(
                max(0, min(100, int(item.valuation_confidence)))
            )

        if scan is not None:
            components.append(
                max(0, min(100, int(scan.technical_score)))
            )

        if item.current_price > 0:
            components.append(100)

        if item.margin_of_safety_pct is not None:
            components.append(100)

        if item.upside_pct is not None:
            components.append(100)

        if not components:
            return 0

        return round(sum(components) / len(components))

    @staticmethod
    def _build_action(
        *,
        score: int,
        signal: str,
    ) -> str:
        """Buduje prostą akcję na podstawie wyniku i sygnału."""

        normalized_signal = str(signal or "").strip().upper()

        if normalized_signal in {"STOP / WERYFIKUJ", "REDUKUJ"}:
            return "WERYFIKUJ"

        if score >= 75 and normalized_signal.startswith("KUP"):
            return "KUP"

        if score >= 60:
            return "OBSERWUJ BLISKO"

        if score >= 40:
            return "OBSERWUJ"

        return "CZEKAJ"

    @staticmethod
    def _build_priority(score: int) -> str:
        """Zamienia AI Score na czytelny priorytet."""

        if score >= 75:
            return "WYSOKI"

        if score >= 55:
            return "ŚREDNI"

        return "NISKI"

    @staticmethod
    def _signal_priority(signal: str) -> int:
        """Nadaje kolejność ważności sygnałom Watchlisty."""

        priorities = {
            "KUP 3": 7,
            "KUP 2": 6,
            "KUP 1": 5,
            "BLISKO ZAKUPU": 4,
            "STOP / WERYFIKUJ": 3,
            "REDUKUJ": 2,
            "CZEKAJ": 1,
            "BRAK KURSU": 0,
        }

        return priorities.get(
            str(signal or "").strip().upper(),
            0,
        )


watchlist_intelligence = WatchlistIntelligence()
