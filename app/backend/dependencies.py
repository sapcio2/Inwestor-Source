from __future__ import annotations

from collections.abc import Generator
from typing import Any, Protocol

from fastapi import Request

from app.api.internal import InwestorAPI


class BackendAPI(Protocol):
    def health(self) -> dict[str, Any]:
        ...

    def portfolio_summary(self, *, user_id: int | None = None) -> dict[str, Any]:
        ...


    def home_assistant_source_user_id(self, reader_user_id: int) -> int | None:
        ...


    def portfolio_performance(self, user_id: int | None = None) -> dict[str, Any]: ...
    def cash_reserve_setting(self, *, user_id: int | None = None) -> dict[str, Any]:
        ...

    def cash_reserve_setting_update(
        self,
        *,
        min_cash_reserve_pct: float,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        ...

    def watchlist_items(
        self,
        *,
        enabled_only: bool = True,
        user_id: int | None = None,
    ) -> list[dict[str, Any]]:
        ...

    def watchlist_item(
        self,
        *,
        market: str,
        ticker: str,
        user_id: int | None = None,
    ) -> dict[str, Any] | None:
        ...

    def watchlist_update_levels(
        self,
        *,
        market: str,
        ticker: str,
        values: dict[str, Any],
    ) -> dict[str, Any] | None:
        ...

    def watchlist_filters(self) -> dict[str, list[str]]:
        ...

    def watchlist_opportunities(
        self,
        *,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        ...

    def dashboard_snapshot(
        self,
        *,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        ...

    def transaction_dividends(
        self,
        *,
        user_id: int | None = None,
        limit: int = 500,
    ) -> dict[str, Any]:
        ...

    def transaction_list(self, *, user_id: int | None = None, **filters: Any) -> dict[str, Any]:
        ...

    def order_list(self, *, user_id: int | None = None, **filters: Any) -> dict[str, Any]:
        ...

    def order_get(self, order_id: int, *, user_id: int | None = None) -> dict[str, Any]:
        ...

    def order_create(self, *, user_id: int | None = None, **values: Any) -> dict[str, Any]:
        ...

    def order_update(
        self,
        order_id: int,
        user_id: int | None = None,
        **values: Any,
    ) -> dict[str, Any]:
        ...

    def order_execute(self, order_id: int, *, user_id: int | None = None) -> dict[str, Any]:
        ...

    def order_cancel(self, order_id: int, *, user_id: int | None = None) -> dict[str, Any]:
        ...

    def order_delete(self, order_id: int, *, user_id: int | None = None) -> dict[str, Any]:
        ...

    def scanner_profiles(self) -> dict[str, Any]: ...
    def scanner_results(self, **filters: Any) -> dict[str, Any]: ...
    def scanner_run(self, *, profile: str, period: str = "1y") -> dict[str, Any]: ...

    def composite_rating_priorities(self, *, market: str = "", limit: int = 100, min_coverage_pct: float = 0.0) -> dict[str, Any]:
        ...


def composite_rating_action_queue(
    self,
    *,
    market: str = "",
    limit: int = 15,
    min_coverage_pct: float = 75.0,
    include_avoid: bool = False,
) -> dict[str, Any]:
    ...


def composite_rating_decision_details(
    self,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    ...


def composite_rating_decision_history(
    self,
    *,
    market: str,
    ticker: str,
    limit: int = 20,
) -> dict[str, Any]:
    ...


def composite_rating_decision_recheck_record(
    self,
    *,
    market: str,
    ticker: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    ...


def financial_statements_import_coverage(
    self,
    *,
    market: str = "",
    limit: int = 25,
    min_annual_reports: int = 2,
) -> dict[str, Any]:
    ...

    def fair_value_proposals(self, *, status: str = "") -> dict[str, Any]: ...
    def fair_value_create(self, *, market: str, ticker: str) -> dict[str, Any]: ...
    def fair_value_review(self, *, proposal_id: int, action: str, note: str = "") -> dict[str, Any]: ...
    def fair_value_history(self, *, market: str = "", ticker: str = "") -> dict[str, Any]: ...


def market_intelligence_composite_rating_ranking(
    self,
    *,
    market: str = "",
    limit: int = 100,
    min_coverage_pct: float = 0.0,
) -> dict[str, Any]:
    ...

    def market_intelligence_composite_rating(
        self,
        *,
        market: str,
        ticker: str,
    ) -> dict[str, Any]:
        ...

    def market_intelligence_status(self) -> dict[str, Any]: ...
    def market_intelligence_fundamentals(self) -> dict[str, Any]: ...
    def market_intelligence_refresh_one(self, *, market: str, ticker: str) -> dict[str, Any]: ...
    def market_intelligence_refresh_all(self) -> dict[str, Any]: ...
    def market_intelligence_universe(self) -> dict[str, Any]: ...
    def market_intelligence_universe_add(self, **values: Any) -> dict[str, Any]: ...
    def market_intelligence_universe_update(self, item_id: int, **values: Any) -> dict[str, Any]: ...
    def market_intelligence_universe_delete(self, item_id: int) -> dict[str, Any]: ...
    def market_intelligence_universe_import(self, **values: Any) -> dict[str, Any]: ...
    def market_intelligence_universe_groups(self) -> dict[str, Any]: ...

    # RC1.13.0a — Automation Backend Foundation
    def automation_status(self) -> dict[str, Any]: ...
    def automation_settings(self) -> dict[str, Any]: ...
    def home_assistant_freshness(self) -> dict[str, Any]: ...
    def automation_recent_runs(self, *, limit: int = 20) -> dict[str, Any]: ...
    def automation_run_details(self, *, run_id: int) -> dict[str, Any]: ...
    def automation_run_full_update(self) -> dict[str, Any]: ...

    def company_card_history(self, *, market: str, ticker: str, period: str = "6m") -> dict[str, Any]: ...
    def market_data_status(self) -> dict[str, Any]: ...
    def market_data_quotes(self) -> dict[str, Any]: ...
    def market_data_refresh(self, *, scope: str = "ALL") -> dict[str, Any]: ...

    def xtb_import_preview(self, *, filename: str, content: bytes) -> dict[str, Any]: ...
    def xtb_import_file(
        self,
        *,
        filename: str,
        content: bytes,
        user_id: int | None = None,
    ) -> dict[str, Any]: ...

    def auth_users_list(self) -> list[dict[str, Any]]: ...
    def auth_user_get(self, user_id: int) -> dict[str, Any]: ...
    def auth_user_create(self, **values: Any) -> dict[str, Any]: ...
    def auth_user_update(self, user_id: int, **values: Any) -> dict[str, Any]: ...
    def auth_user_set_enabled(self, user_id: int, enabled: bool) -> dict[str, Any]: ...
    def auth_user_reset_password(self, user_id: int, *, new_password: str) -> dict[str, Any]: ...
    def auth_user_delete(self, user_id: int) -> dict[str, Any]: ...
    def auth_change_own_password(self, user_id: int, *, current_password: str,
                                 new_password: str) -> dict[str, Any]: ...

    def auth_login(self, *, username: str, password: str, duration_hours: int,
                   client_name: str = "", remote_address: str = "", user_agent: str = "") -> dict[str, Any]:
        ...

    def auth_resolve(self, token: str) -> dict[str, Any]:
        ...

    def auth_logout(self, token: str) -> dict[str, Any]:
        ...

    def auth_sessions(
        self,
        user_id: int,
    ) -> list[dict[str, Any]]:
        ...

    def auth_revoke_session(
        self,
        user_id: int,
        session_id: int,
    ) -> dict[str, Any]:
        ...

    def auth_logout_all(
        self,
        user_id: int,
        *,
        except_session_id: int | None = None,
    ) -> int:
        ...

    def auth_rotate(self, token: str) -> dict[str, Any]:
        ...


    def close(self) -> None:
        ...


def get_backend_api(
    request: Request,
) -> Generator[BackendAPI, None, None]:
    api = request.app.state.api_factory()
    try:
        yield api
    finally:
        api.close()


def default_api_factory() -> InwestorAPI:
    return InwestorAPI()
