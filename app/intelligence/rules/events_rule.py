"""
Ocena najbliższych wydarzeń dotyczących spółek z portfela.
"""

from app.core.services.events_service import events_service

from .base_rule import BaseRule, RuleResult


class EventsRule(BaseRule):

    name = "Events"

    def evaluate(self):

        result = RuleResult()

        events = events_service.get_upcoming_events(
            limit=10,
            days_to=30,
            holdings_only=True,
        )

        if not events:
            result.score += 5
            result.reasons.append(
                "Brak ważnych wydarzeń dla portfela w ciągu 30 dni."
            )
            return result

        urgent_events = [
            event
            for event in events
            if event.days <= 3
        ]

        near_events = [
            event
            for event in events
            if 4 <= event.days <= 7
        ]

        if urgent_events:
            result.score -= 20

            first_event = urgent_events[0]

            result.warnings.append(
                (
                    f"{first_event.ticker}: "
                    f"{first_event.event_type} "
                    f"za {first_event.days} dni."
                )
            )

            if len(urgent_events) > 1:
                result.warnings.append(
                    (
                        f"Łącznie {len(urgent_events)} wydarzenia "
                        "dla portfela przypadają w ciągu 3 dni."
                    )
                )

        elif near_events:
            result.score -= 10

            first_event = near_events[0]

            result.warnings.append(
                (
                    f"{first_event.ticker}: "
                    f"{first_event.event_type} "
                    f"za {first_event.days} dni."
                )
            )

        else:
            result.score -= 3
            result.reasons.append(
                (
                    f"W ciągu 30 dni przypada "
                    f"{len(events)} wydarzeń dla portfela."
                )
            )

        return result
