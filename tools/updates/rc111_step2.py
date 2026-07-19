"""
RC1.11 krok 2
Integracja PortfolioIntelligence ze ScannerService.

Zmiany:
- automatyczne pobieranie skanów pozycji portfela,
- wykorzystanie technical_score, trendu, sygnału i RSI,
- rozszerzenie PortfolioInsight,
- prezentacja danych technicznych w PortfolioWidget.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

INTELLIGENCE_FILE = (
    ROOT / "app/intelligence/portfolio_intelligence.py"
)
WIDGET_FILE = (
    ROOT / "app/dashboard/widgets/portfolio_widget.py"
)
BACKUP_DIR = ROOT / "tools/backups"


def replace_once(
    text: str,
    old: str,
    new: str,
    description: str,
) -> str:
    """Zastępuje dokładnie jedno oczekiwane wystąpienie."""

    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{description}: oczekiwano 1 wystąpienia, "
            f"znaleziono {count}."
        )

    return text.replace(old, new, 1)


def backup_file(path: Path, backup_name: str) -> None:
    """Tworzy kopię bezpieczeństwa pliku."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = BACKUP_DIR / backup_name
    shutil.copy2(path, backup_path)

    print(f"Backup: {backup_path.relative_to(ROOT)}")


def update_portfolio_intelligence() -> None:
    """Podłącza PortfolioIntelligence do ScannerService."""

    text = INTELLIGENCE_FILE.read_text(encoding="utf-8")

    text = replace_once(
        text,
        """from app.core.services.portfolio_service import PortfolioPosition
""",
        """from app.core.services.portfolio_service import PortfolioPosition
from app.core.services.scanner_service import (
    ScannerSnapshot,
    scanner_service,
)
""",
        "Dodanie importu ScannerService",
    )

    text = replace_once(
        text,
        """    confidence: int
    recommendation: str
    reasons: list[str] = field(default_factory=list)
""",
        """    confidence: int
    recommendation: str

    technical_score: int | None = None
    scan_signal: str = ""
    rsi: float | None = None
    scan_time: str = ""

    reasons: list[str] = field(default_factory=list)
""",
        "Rozszerzenie PortfolioInsight",
    )

    old_rank = '''    def rank_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> PortfolioRanking:
        """
        Analizuje pozycje i buduje podsumowanie całego portfela.
        """

        insights = self.analyze_portfolio(
            positions,
            trends=trends,
            upcoming_events=upcoming_events,
        )

        return self.build_ranking(insights)
'''

    new_rank = '''    def rank_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> PortfolioRanking:
        """
        Analizuje pozycje i buduje podsumowanie całego portfela.

        Wyniki techniczne są automatycznie pobierane przez
        ScannerService. Parametr trends pozostaje dostępny dla
        zgodności ze starszym kodem i może nadpisać trend skanera.
        """

        insights = self.analyze_portfolio(
            positions,
            trends=trends,
            upcoming_events=upcoming_events,
        )

        return self.build_ranking(insights)
'''

    text = replace_once(
        text,
        old_rank,
        new_rank,
        "Aktualizacja rank_portfolio",
    )

    old_analyze_position = '''    def analyze_position(
        self,
        position: PortfolioPosition,
        *,
        trend: str = "NEUTRAL",
        has_upcoming_event: bool = False,
    ) -> PortfolioInsight:
        """
        Analizuje rzeczywistą pozycję pobraną z PortfolioService.
        """

        return self.analyze(
            ticker=position.ticker,
            position_weight=position.position_weight,
            profit_loss_pct=position.profit_loss_pct,
            trend=trend,
            has_upcoming_event=has_upcoming_event,
        )
'''

    new_analyze_position = '''    def analyze_position(
        self,
        position: PortfolioPosition,
        *,
        scan: ScannerSnapshot | None = None,
        trend: str | None = None,
        has_upcoming_event: bool = False,
    ) -> PortfolioInsight:
        """
        Analizuje rzeczywistą pozycję pobraną z PortfolioService.

        Jeżeli jest dostępny wynik skanera, analiza wykorzystuje:
        - trend techniczny,
        - technical_score,
        - sygnał skanera,
        - RSI,
        - czas wykonania skanu.
        """

        effective_trend = trend

        if effective_trend is None:
            effective_trend = (
                scan.normalized_trend
                if scan is not None
                else "NEUTRAL"
            )

        return self.analyze(
            ticker=position.ticker,
            position_weight=position.position_weight,
            profit_loss_pct=position.profit_loss_pct,
            trend=effective_trend,
            has_upcoming_event=has_upcoming_event,
            technical_score=(
                scan.technical_score
                if scan is not None
                else None
            ),
            scan_signal=(
                scan.scan_signal
                if scan is not None
                else ""
            ),
            rsi=(
                scan.rsi
                if scan is not None
                else None
            ),
            scan_time=(
                scan.scan_time
                if scan is not None
                else ""
            ),
        )
'''

    text = replace_once(
        text,
        old_analyze_position,
        new_analyze_position,
        "Aktualizacja analyze_position",
    )

    old_analyze_portfolio = '''    def analyze_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> list[PortfolioInsight]:
        """
        Analizuje wszystkie pozycje i zwraca ranking według oceny.

        Najwyżej ocenione pozycje znajdują się na początku listy.
        """

        trends = trends or {}
        upcoming_events = upcoming_events or set()

        insights = [
            self.analyze_position(
                position,
                trend=trends.get(
                    position.ticker.upper(),
                    "NEUTRAL",
                ),
                has_upcoming_event=(
                    position.ticker.upper() in upcoming_events
                ),
            )
            for position in positions
        ]

        return sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )
'''

    new_analyze_portfolio = '''    def analyze_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> list[PortfolioInsight]:
        """
        Analizuje wszystkie pozycje i zwraca ranking według oceny.

        ScannerService pobiera wyniki dla wszystkich tickerów
        jednym zapytaniem do bazy danych.
        """

        trends = {
            str(ticker).strip().upper(): str(trend).strip().upper()
            for ticker, trend in (trends or {}).items()
        }

        upcoming_events = {
            str(ticker).strip().upper()
            for ticker in (upcoming_events or set())
        }

        scans = scanner_service.get_scans(
            position.ticker
            for position in positions
        )

        insights: list[PortfolioInsight] = []

        for position in positions:
            ticker = position.ticker.strip().upper()
            scan = scans.get(ticker)

            trend_override = trends.get(ticker)

            insights.append(
                self.analyze_position(
                    position,
                    scan=scan,
                    trend=trend_override,
                    has_upcoming_event=(
                        ticker in upcoming_events
                    ),
                )
            )

        return sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )
'''

    text = replace_once(
        text,
        old_analyze_portfolio,
        new_analyze_portfolio,
        "Aktualizacja analyze_portfolio",
    )

    old_signature = '''    def analyze(
        self,
        ticker: str,
        *,
        position_weight: float = 0.0,
        profit_loss_pct: float = 0.0,
        trend: str = "NEUTRAL",
        has_upcoming_event: bool = False,
    ) -> PortfolioInsight:
'''

    new_signature = '''    def analyze(
        self,
        ticker: str,
        *,
        position_weight: float = 0.0,
        profit_loss_pct: float = 0.0,
        trend: str = "NEUTRAL",
        has_upcoming_event: bool = False,
        technical_score: int | None = None,
        scan_signal: str = "",
        rsi: float | None = None,
        scan_time: str = "",
    ) -> PortfolioInsight:
'''

    text = replace_once(
        text,
        old_signature,
        new_signature,
        "Rozszerzenie analyze",
    )

    old_doc = '''        - trend: UP, DOWN albo NEUTRAL,
        - has_upcoming_event: raport lub inne ważne wydarzenie.
        """
'''

    new_doc = '''        - trend: UP, DOWN albo NEUTRAL,
        - has_upcoming_event: raport lub inne ważne wydarzenie,
        - technical_score: ocena techniczna skanera 0-100,
        - scan_signal: tekstowy sygnał skanera,
        - rsi: bieżąca wartość RSI,
        - scan_time: czas ostatniego skanu.
        """
'''

    text = replace_once(
        text,
        old_doc,
        new_doc,
        "Rozszerzenie dokumentacji analyze",
    )

    old_score_block = '''        score += self._score_trend(
            trend=normalized_trend,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_position_weight(
'''

    new_score_block = '''        score += self._score_trend(
            trend=normalized_trend,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_technical(
            technical_score=technical_score,
            scan_signal=scan_signal,
            rsi=rsi,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_position_weight(
'''

    text = replace_once(
        text,
        old_score_block,
        new_score_block,
        "Dodanie oceny technicznej",
    )

    old_return = '''            confidence=confidence,
            recommendation=recommendation,
            reasons=reasons,
            warnings=warnings,
        )
'''

    new_return = '''            confidence=confidence,
            recommendation=recommendation,
            technical_score=technical_score,
            scan_signal=scan_signal.strip(),
            rsi=rsi,
            scan_time=scan_time,
            reasons=reasons,
            warnings=warnings,
        )
'''

    text = replace_once(
        text,
        old_return,
        new_return,
        "Przekazanie danych skanera do PortfolioInsight",
    )

    technical_method = '''
    @staticmethod
    def _score_technical(
        technical_score: int | None,
        scan_signal: str,
        rsi: float | None,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """
        Zamienia ocenę skanera 0-100 na korektę wyniku -20 do +20.

        Neutralnym punktem jest 50. Dzięki temu wynik skanera
        wzmacnia ocenę pozycji, ale nie zastępuje kontroli ryzyka,
        udziału pozycji i bieżącego wyniku inwestycji.
        """

        if technical_score is None:
            warnings.append(
                "Brak aktualnego wyniku skanera technicznego."
            )
            return 0

        normalized_score = max(
            0,
            min(int(technical_score), 100),
        )

        adjustment = round(
            (normalized_score - 50) * 0.4
        )
        adjustment = max(-20, min(adjustment, 20))

        signal = scan_signal.strip()

        if normalized_score >= 75:
            reasons.append(
                f"Silna ocena techniczna: "
                f"{normalized_score}/100."
            )
        elif normalized_score >= 55:
            reasons.append(
                f"Dodatnia ocena techniczna: "
                f"{normalized_score}/100."
            )
        elif normalized_score < 40:
            warnings.append(
                f"Słaba ocena techniczna: "
                f"{normalized_score}/100."
            )
        else:
            reasons.append(
                f"Neutralna ocena techniczna: "
                f"{normalized_score}/100."
            )

        if signal:
            reasons.append(
                f"Sygnał skanera: {signal}."
            )

        if rsi is not None:
            if rsi >= 75:
                warnings.append(
                    f"RSI {rsi:.1f} wskazuje możliwe wykupienie."
                )
                adjustment -= 3
            elif rsi <= 25:
                warnings.append(
                    f"RSI {rsi:.1f} wskazuje silne wyprzedanie."
                )
            else:
                reasons.append(
                    f"RSI znajduje się na poziomie {rsi:.1f}."
                )

        return max(-20, min(adjustment, 20))

'''

    marker = '''    @staticmethod
    def _score_trend(
'''

    if text.count(marker) != 1:
        raise RuntimeError(
            "Nie znaleziono miejsca na metodę _score_technical."
        )

    text = text.replace(
        marker,
        technical_method + marker,
        1,
    )

    INTELLIGENCE_FILE.write_text(text, encoding="utf-8")
    print(
        "Zaktualizowano: "
        f"{INTELLIGENCE_FILE.relative_to(ROOT)}"
    )


def update_portfolio_widget() -> None:
    """Rozszerza widok rankingu o dane techniczne."""

    text = WIDGET_FILE.read_text(encoding="utf-8")

    old_best_stock = '''                text=(
                    f"🏆 Najlepsza: "
                    f"{best_stock.ticker} • "
                    f"{best_stock.score}/100"
                ),
'''

    new_best_stock = '''                text=(
                    f"🏆 Najlepsza: "
                    f"{best_stock.ticker} • "
                    f"{best_stock.score}/100"
                    f"{self._technical_suffix(best_stock)}"
                ),
'''

    text = replace_once(
        text,
        old_best_stock,
        new_best_stock,
        "Rozszerzenie najlepszej pozycji",
    )

    old_best_buy = '''                text=(
                    f"🛒 Obserwuj pod zakup: "
                    f"{best_buy.ticker} • "
                    f"{best_buy.buy_strength}/100"
                ),
'''

    new_best_buy = '''                text=(
                    f"🛒 Obserwuj pod zakup: "
                    f"{best_buy.ticker} • "
                    f"{best_buy.buy_strength}/100"
                    f"{self._signal_suffix(best_buy)}"
                ),
'''

    text = replace_once(
        text,
        old_best_buy,
        new_best_buy,
        "Rozszerzenie kandydata do zakupu",
    )

    helper_methods = '''
    @staticmethod
    def _trend_icon(trend: str) -> str:
        """Zwraca czytelny symbol trendu."""

        return {
            "UP": "↑",
            "DOWN": "↓",
            "NEUTRAL": "→",
        }.get(str(trend).upper(), "→")

    @classmethod
    def _technical_suffix(cls, insight) -> str:
        """Buduje krótki opis wyniku technicznego."""

        parts = [
            f" • {cls._trend_icon(insight.trend)} "
            f"{insight.trend}"
        ]

        if insight.technical_score is not None:
            parts.append(
                f" • techn. {insight.technical_score}/100"
            )

        return "".join(parts)

    @staticmethod
    def _signal_suffix(insight) -> str:
        """Dodaje sygnał skanera do kandydata zakupowego."""

        signal = str(insight.scan_signal).strip()

        if not signal:
            return ""

        return f" • {signal}"

'''

    refresh_marker = '''    def refresh(self):
'''

    if text.count(refresh_marker) != 1:
        raise RuntimeError(
            "Nie znaleziono metody refresh w PortfolioWidget."
        )

    text = text.replace(
        refresh_marker,
        helper_methods + refresh_marker,
        1,
    )

    WIDGET_FILE.write_text(text, encoding="utf-8")
    print(
        "Zaktualizowano: "
        f"{WIDGET_FILE.relative_to(ROOT)}"
    )


def compile_files() -> None:
    """Sprawdza składnię zmodyfikowanych modułów."""

    for path in (
        INTELLIGENCE_FILE,
        WIDGET_FILE,
        ROOT / "app/core/services/scanner_service.py",
    ):
        py_compile.compile(str(path), doraise=True)
        print(
            f"Kompilacja OK: {path.relative_to(ROOT)}"
        )


def integration_test() -> None:
    """Wykonuje test PortfolioService + ScannerService."""

    from app.core.services.portfolio_service import (
        portfolio_service,
    )
    from app.core.services.scanner_service import (
        scanner_service,
    )
    from app.intelligence.portfolio_intelligence import (
        portfolio_intelligence,
    )

    positions = portfolio_service.get_positions()

    if not positions:
        print(
            "Test integracyjny: OK — brak otwartych pozycji."
        )
        return

    tickers = [
        position.ticker
        for position in positions
    ]

    scans = scanner_service.get_scans(tickers)
    ranking = portfolio_intelligence.rank_portfolio(
        positions
    )

    print("Test integracyjny: OK")
    print(f"  Pozycje: {len(positions)}")
    print(f"  Dostępne skany: {len(scans)}")
    print(
        f"  Jakość portfela: "
        f"{ranking.portfolio_score}/100"
    )

    for insight in ranking.insights[:5]:
        technical = (
            f"{insight.technical_score}/100"
            if insight.technical_score is not None
            else "brak"
        )

        signal = insight.scan_signal or "brak"

        print(
            f"  {insight.ticker}: "
            f"wynik={insight.score}/100, "
            f"techniczny={technical}, "
            f"trend={insight.trend}, "
            f"sygnał={signal}"
        )


def main() -> None:
    if not INTELLIGENCE_FILE.exists():
        raise FileNotFoundError(INTELLIGENCE_FILE)

    if not WIDGET_FILE.exists():
        raise FileNotFoundError(WIDGET_FILE)

    backup_file(
        INTELLIGENCE_FILE,
        "portfolio_intelligence_before_rc111_step2.py",
    )
    backup_file(
        WIDGET_FILE,
        "portfolio_widget_before_rc111_step2.py",
    )

    update_portfolio_intelligence()
    update_portfolio_widget()
    compile_files()
    integration_test()

    print()
    print("RC1.11.2 zakończony pomyślnie.")


if __name__ == "__main__":
    main()
