"""
Events Service
==============

Przygotowuje dane o najbliższych wydarzeniach
do wyświetlenia na dashboardzie.

Korzysta z istniejącego modułu events_center.
"""

from dataclasses import dataclass

from app.database.db import connect
from app.services.events_center import event_center


@dataclass(frozen=True, slots=True)
class DashboardEvent:
    """Pojedyncze wydarzenie prezentowane na dashboardzie."""

    event_date: str
    ticker: str
    company_name: str
    event_type: str
    days: int
    urgency: str
    in_portfolio: bool


class EventsService:
    """Udostępnia najbliższe wydarzenia dla dashboardu."""

    def get_upcoming_events(
        self,
        limit: int = 5,
        days_to: int = 30,
        holdings_only: bool = False,
    ) -> list[DashboardEvent]:
        conn = connect()

        try:
            rows = event_center(
                conn,
                days_from=0,
                days_to=days_to,
                holdings_only=holdings_only,
            )
        finally:
            conn.close()

        events = []

        for row in rows[:limit]:
            events.append(
                DashboardEvent(
                    event_date=str(row.get("event_date", "")),
                    ticker=str(row.get("ticker", "")),
                    company_name=str(row.get("company_name", "")),
                    event_type=str(row.get("event_type", "")),
                    days=int(row.get("days", 0)),
                    urgency=str(row.get("urgency", "")),
                    in_portfolio=bool(row.get("in_portfolio", False)),
                )
            )

        return events


events_service = EventsService()
