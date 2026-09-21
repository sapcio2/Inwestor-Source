from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HealthResponse(StrictModel):
    status: str
    service: str
    version: str
    database: str
    schema_version: int
    plugins: int


class PortfolioSummaryResponse(StrictModel):
    position_count: int
    value_pln: float
    gain_pln: float
    gain_pct: float
    total_cash_pln: float
    reserved_cash_pln: float
    available_cash_pln: float
    net_worth_pln: float


class PortfolioCashAccountResponse(StrictModel):
    account_number: str
    total: float
    reserved: float
    available: float


class PortfolioCashResponse(StrictModel):
    total: float
    reserved: float
    available: float
    accounts: list[PortfolioCashAccountResponse]


class PortfolioAllocationItemResponse(StrictModel):
    name: str
    value_pln: float
    weight_pct: float


class PortfolioAllocationResponse(StrictModel):
    markets: list[PortfolioAllocationItemResponse]
    sectors: list[PortfolioAllocationItemResponse]
    currencies: list[PortfolioAllocationItemResponse]
    account_types: list[PortfolioAllocationItemResponse]


class PortfolioPositionResponse(StrictModel):
    account_number: str
    account_type: str
    ticker: str
    ticker_full: str
    name: str
    market: str
    currency: str
    shares: float
    average_price: float
    current_price: float
    fx: float
    cost_pln: float
    value_pln: float
    unrealized_pln: float
    return_pct: float
    realized_result: float
    position_weight_pct: float
    sector: str
    liquidity_risk: str
    quote_time: str


class PortfolioResponse(StrictModel):
    summary: PortfolioSummaryResponse
    cash: PortfolioCashResponse
    allocation: PortfolioAllocationResponse
    positions: list[PortfolioPositionResponse]


class WatchlistItemResponse(StrictModel):
    id: int
    ticker: str
    name: str
    market: str
    currency: str
    group_name: str
    sector: str
    index_name: str
    current_price: float
    quote_time: str
    buy1: float | None
    buy2: float | None
    buy3: float | None
    fair_value: float | None
    fair_value_source: str
    margin_of_safety_pct: float | None
    upside_pct: float | None
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str
    dividend_yield: float | None
    next_dividend_ex_date: str
    next_dividend_payment_date: str
    stop_loss: float | None
    take_profit: float | None
    target_weight: float | None
    notes: str
    enabled: bool
    signal: str
    change_pct: float | None = None
    monitoring_status: str = ""
    quote_status: str = ""


class WatchlistCreateRequest(StrictModel):
    ticker: str
    market: str
    name: str = ""
    currency: str = ""


class WatchlistLevelsUpdateRequest(StrictModel):
    buy1: float | None = None
    buy2: float | None = None
    buy3: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    fair_value: float | None = None
    target_weight: float | None = None
    notes: str | None = None


class WatchlistResponse(StrictModel):
    total: int
    items: list[WatchlistItemResponse]


class WatchlistFiltersResponse(StrictModel):
    markets: list[str]
    groups: list[str]
    sectors: list[str]
    indexes: list[str]


class DashboardResponse(StrictModel):
    is_complete: bool
    errors: list[str]
    summary: dict[str, Any] | None
    positions: list[dict[str, Any]]
    ranking: dict[str, Any] | None
    purchase_plan: dict[str, Any]
    recommendation: dict[str, Any] | None
    action_recommendation: dict[str, Any] | None = None
    decision_items: list[dict[str, Any]] = []
    portfolio_health: dict[str, Any] | None = None
    ai_advisor: dict[str, Any] | None = None
    market_context: dict[str, Any] | None = None
    decisions: list[dict[str, Any]]
    events: list[dict[str, Any]]
    status: dict[str, Any] | None


class DashboardStatusResponse(StrictModel):
    status: dict[str, Any] | None
    errors: list[str]


class DashboardRecommendationResponse(StrictModel):
    recommendation: dict[str, Any] | None
    errors: list[str]


class DashboardCollectionResponse(StrictModel):
    total: int
    items: list[dict[str, Any]]
    errors: list[str]


class DashboardPurchasePlanResponse(StrictModel):
    purchase_plan: dict[str, Any]
    errors: list[str]

class WebDashboardSummaryResponse(StrictModel):
    backend: dict[str, Any]
    websocket: dict[str, Any]
    tasks: dict[str, Any]
    orders: dict[str, Any]


class DecisionCenterSummaryResponse(StrictModel):
    total: int
    buy: int
    hold: int
    sell: int
    high_risk: int


class DecisionCenterPriorityResponse(StrictModel):
    type: str
    ticker: str
    reason: str
    warning: str
    action: str
    confidence: int


class DecisionCenterRuleImpactResponse(StrictModel):
    rule_name: str
    raw_score: int
    weight: float
    weighted_score: int


class DecisionCenterRecommendationResponse(StrictModel):
    level: Literal["BUY", "HOLD", "SELL"]
    readiness_score: int
    confidence: int
    risk: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
    summary: str
    next_action: str
    reasons: list[str]
    warnings: list[str]
    rule_impacts: list[DecisionCenterRuleImpactResponse]


class DecisionCenterActionPlanResponse(StrictModel):
    ticker: str
    action: str
    status: Literal["READY", "WATCH", "INCOMPLETE", "BLOCKED"]
    suggested_quantity: int
    estimated_cost: float
    entry_from: float | None
    entry_to: float | None
    max_entry: float | None
    stop_loss: float | None
    take_profit: float | None
    buy_strength: int
    confidence: int
    risk: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
    priority: int
    reasons: list[str]
    warnings: list[str]


class DecisionCenterPortfolioAlertResponse(StrictModel):
    code: str
    severity: str
    title: str
    message: str
    ticker: str
    value: float | None
    threshold: float | None


class DecisionCenterPortfolioRecommendationResponse(StrictModel):
    code: str
    priority: int
    title: str
    action: str
    reason: str
    ticker: str


class DecisionCenterPortfolioHealthResponse(StrictModel):
    overall_score: int
    risk_score: int
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
    diversification_score: int
    cash_score: int
    concentration_score: int
    sector_score: int
    market_score: int
    currency_score: int
    cash_pct: float
    largest_position_ticker: str
    largest_position_pct: float
    largest_market: str
    largest_market_pct: float
    largest_currency: str
    largest_currency_pct: float
    sector_data_coverage_pct: float
    alerts: list[DecisionCenterPortfolioAlertResponse]
    recommendations: list[DecisionCenterPortfolioRecommendationResponse]


class DecisionCenterItemResponse(StrictModel):
    investment_action: str = "HOLD"
    portfolio_constraint: str = "UNKNOWN"
    portfolio_action: str = "UNKNOWN"
    current_weight_pct: float | None = None
    max_weight_pct: float | None = None
    portfolio_constraint_reason: str = ""
    final_guidance: str = ""
    event_days: int | None = None
    event_type: str = ""
    event_context: str = ""
    ticker: str
    name: str
    market: str
    recommendation: Literal["BUY", "HOLD", "SELL"]
    score: int
    confidence: int
    risk: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
    priority: int
    current_price: float
    fair_value: float | None
    margin_of_safety_pct: float | None
    has_valuation: bool
    fair_value_source: str
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str
    buy_strength: int
    sell_strength: int
    explanation: str
    positive_factors: list[str]
    negative_factors: list[str]
    next_action: str


class AttentionItemResponse(StrictModel):
    severity: str
    category: str
    market: str = ""
    ticker: str = ""
    title: str
    reason: str
    action: str
    source: str
    priority: int = 0


class AttentionBriefResponse(StrictModel):
    status: str
    message: str
    attention_count: int
    critical_count: int = 0
    high_count: int = 0
    checked_count: int = 0
    quiet_count: int = 0
    items: list[AttentionItemResponse] = []
    limit: int = 5
    automatic_trading: bool = False


class DecisionCenterResponse(StrictModel):
    generated_at: str
    portfolio_score: int
    summary: DecisionCenterSummaryResponse
    priority: DecisionCenterPriorityResponse
    recommendation: DecisionCenterRecommendationResponse
    action_plan: DecisionCenterActionPlanResponse | None
    portfolio_health: DecisionCenterPortfolioHealthResponse | None
    items: list[DecisionCenterItemResponse]


class AIAdvisorRecommendationResponse(StrictModel):
    priority: int = Field(ge=0, le=100)
    category: str
    title: str
    summary: str
    reason: str
    action: str
    expected_impact: int
    affected_ticker: str
    confidence: int = Field(ge=0, le=100)
    blocking_issue: str
    source_code: str


class AIAdvisorPortfolioAlertResponse(StrictModel):
    code: str
    severity: str
    title: str
    message: str
    ticker: str
    value: float | None
    threshold: float | None


class AIAdvisorPortfolioRecommendationResponse(StrictModel):
    code: str
    priority: int = Field(ge=0, le=100)
    title: str
    action: str
    reason: str
    ticker: str


class AIAdvisorPortfolioHealthResponse(StrictModel):
    overall_score: int = Field(ge=0, le=100)
    risk_score: int = Field(ge=0, le=100)
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
    diversification_score: int = Field(ge=0, le=100)
    cash_score: int = Field(ge=0, le=100)
    concentration_score: int = Field(ge=0, le=100)
    cash_pct: float
    largest_position_ticker: str
    largest_position_pct: float
    largest_market: str
    largest_market_pct: float
    largest_currency: str
    largest_currency_pct: float
    sector_data_coverage_pct: float
    alerts: list[AIAdvisorPortfolioAlertResponse]
    recommendations: list[AIAdvisorPortfolioRecommendationResponse]


class MarketBreadthResponse(StrictModel):
    state: Literal[
        "BROAD_STRENGTH",
        "NARROW_STRENGTH",
        "MIXED",
        "BROAD_WEAKNESS",
        "UNKNOWN",
    ]
    confidence: int = Field(ge=0, le=100)
    advances: int | None
    declines: int | None
    unchanged: int | None
    advancing_pct: float | None
    above_ma_pct: float | None
    summary: str
    source: str


class MarketRegimeResponse(StrictModel):
    regime: Literal[
        "STRONG_BULL",
        "HEALTHY_BULL",
        "NARROW_BULL",
        "SIDEWAYS",
        "DISTRIBUTION",
        "CORRECTION",
        "PANIC",
        "UNKNOWN",
    ]
    confidence: int = Field(ge=0, le=100)
    summary: str
    recommended_exposure_pct: int = Field(ge=0, le=100)
    position_size_pct: int = Field(ge=0, le=100)
    cash_target_min_pct: int = Field(ge=0, le=100)
    cash_target_max_pct: int = Field(ge=0, le=100)
    buy_policy: str
    risk_multiplier: float = Field(ge=0)
    source: str


class TransactionSizingResponse(StrictModel):
    ticker: str
    status: Literal[
        "READY",
        "REDUCED",
        "WATCH",
        "BLOCKED",
        "INSUFFICIENT_DATA",
    ]
    suggested_quantity: int = Field(ge=0)
    suggested_amount: float = Field(ge=0)
    standard_amount: float = Field(ge=0)
    regime_adjusted_amount: float = Field(ge=0)
    max_position_amount: float = Field(ge=0)
    available_cash: float = Field(ge=0)
    cash_after_purchase: float = Field(ge=0)
    cash_pct_after_purchase: float = Field(ge=0)
    position_weight_after_pct: float = Field(ge=0)
    position_size_pct: int = Field(ge=0, le=100)
    blocking_reason: str
    summary: str
    max_affordable_amount: float = Field(ge=0)
    missing_cash_for_standard_amount: float = Field(ge=0)
    standard_amount_usage_pct: float = Field(ge=0)
    required_cash_buffer_amount: float = Field(ge=0)
    missing_cash_to_start_purchase: float = Field(ge=0)


class AIAdvisorActionStepResponse(StrictModel):
    order: int = Field(ge=1)
    title: str
    detail: str
    status: str


class AIAdvisorActionPlanResponse(StrictModel):
    status: str
    headline: str
    steps: list[AIAdvisorActionStepResponse]


class AIAdvisorConfidenceFactorResponse(StrictModel):
    code: str
    label: str
    impact: int = Field(ge=0)
    direction: str
    detail: str


class AIAdvisorConfidenceResponse(StrictModel):
    score: int = Field(ge=0, le=100)
    level: str
    summary: str
    positive_factors: list[AIAdvisorConfidenceFactorResponse]
    negative_factors: list[AIAdvisorConfidenceFactorResponse]
    components: list[AIAdvisorConfidenceFactorResponse]


class AIAdvisorExplanationReasonResponse(StrictModel):
    order: int = Field(ge=1)
    code: str
    title: str
    detail: str
    impact: int = Field(ge=0, le=100)
    tone: str


class AIAdvisorExplainabilityResponse(StrictModel):
    headline: str
    primary_reason: str
    positive_reasons: list[AIAdvisorExplanationReasonResponse]
    caution_reasons: list[AIAdvisorExplanationReasonResponse]


class AIAdvisorResponse(StrictModel):
    generated_at: str
    headline: str
    summary: str
    primary_decision: AIAdvisorRecommendationResponse | None
    best_opportunity: AIAdvisorRecommendationResponse | None
    largest_risk: AIAdvisorRecommendationResponse | None
    recommendations: list[AIAdvisorRecommendationResponse]
    portfolio_health: AIAdvisorPortfolioHealthResponse | None
    market_breadth: MarketBreadthResponse | None = None
    market_regime: MarketRegimeResponse | None = None
    transaction_sizing: TransactionSizingResponse | None = None
    action_plan_steps: AIAdvisorActionPlanResponse | None = None
    advisor_confidence: AIAdvisorConfidenceResponse | None = None
    advisor_explainability: AIAdvisorExplainabilityResponse | None = None


class TransactionSummaryResponse(StrictModel):
    buy_count: int
    sell_count: int
    quantity_total: float
    turnover_total: float
    fees_total: float


class TransactionResponse(StrictModel):
    id: int
    xtb_id: str
    trade_time: str
    side: Literal["BUY", "SELL"]
    ticker: str
    ticker_full: str
    name: str
    market: str
    currency: str
    quantity: float
    price: float
    amount: float
    fee: float
    account_number: str
    account_type: str
    source_file: str
    comment: str


class TransactionListResponse(StrictModel):
    total: int
    limit: int
    offset: int
    summary: TransactionSummaryResponse
    items: list[TransactionResponse]


class PendingOrderResponse(StrictModel):
    id: int
    created_at: str
    account_number: str
    account_type: str
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: float
    limit_price: float
    reserved_amount: float
    currency: str
    status: Literal["ACTIVE", "EXECUTED", "CANCELLED"]
    source: str
    note: str


class PendingOrderListResponse(StrictModel):
    total: int
    active_count: int
    reserved_total: float
    items: list[PendingOrderResponse]


class PendingOrderWriteRequest(StrictModel):
    account_number: str = Field(min_length=1)
    account_type: str = Field(min_length=1)
    ticker: str = Field(min_length=1)
    side: Literal["BUY", "SELL"]
    quantity: float = Field(gt=0)
    limit_price: float = Field(gt=0)
    currency: Literal["PLN", "EUR", "USD"] = "PLN"
    note: str = ""


class PendingOrderMutationResponse(StrictModel):
    status: str
    order: PendingOrderResponse


class AuthLoginRequest(StrictModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=256)
    remember_me: bool = False
    client_name: str = Field(default="", max_length=120)


class AuthUserResponse(StrictModel):
    id: int
    username: str
    display_name: str
    role: Literal["ADMIN", "USER", "READONLY"]
    enabled: bool
    must_change_password: bool
    created_at: str
    updated_at: str
    last_login_at: str


class AuthLoginResponse(StrictModel):
    status: Literal["authenticated"]
    user: AuthUserResponse
    expires_at: str
    session_id: int


class AuthLogoutResponse(StrictModel):
    status: Literal["logged_out"]


class AuthApiTokenCreateRequest(StrictModel):
    name: str = Field(default="Home Assistant", min_length=1, max_length=120)

class AuthApiTokenResponse(StrictModel):
    id: int
    user_id: int
    name: str
    created_at: str
    last_used_at: str
    expires_at: str
    revoked_at: str
    revoked: bool

class AuthApiTokenCreateResponse(StrictModel):
    status: Literal["created"]
    token: str
    item: AuthApiTokenResponse

class AuthApiTokenListResponse(StrictModel):
    total: int
    items: list[AuthApiTokenResponse]

class AuthApiTokenMutationResponse(StrictModel):
    status: Literal["revoked"]
    item: AuthApiTokenResponse


class HomeAssistantStatusResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA5a"]
    read_only: Literal[True]
    private_data_exposed: Literal[False]
    authentication: Literal["bearer_api_token"]
    user_id: int
    username: str
    role: Literal["READONLY"]
    capabilities: list[str]


class HomeAssistantPortfolioSummary(StrictModel):
    position_count: int
    value_pln: float
    gain_pln: float
    gain_pct: float
    total_cash_pln: float
    reserved_cash_pln: float
    available_cash_pln: float
    net_worth_pln: float


class HomeAssistantPortfolioResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA5b"]
    read_only: Literal[True]
    reader_user_id: int
    source_user_id: int
    summary: HomeAssistantPortfolioSummary


class HomeAssistantWatchlistItem(StrictModel):
    ticker: str
    name: str
    market: str
    currency: str
    current_price: float
    sector: str
    quote_time: str


class HomeAssistantWatchlistResponse(StrictModel):
    status: str
    service: str
    foundation: str
    read_only: bool
    reader_user_id: int
    source_user_id: int
    items: list[HomeAssistantWatchlistItem]


class HomeAssistantBuySignalItem(StrictModel):
    ticker: str
    name: str
    market: str
    currency: str
    current_price: float
    quote_time: str
    signal: Literal["KUP 1", "KUP 2", "KUP 3"]


class HomeAssistantBuySignalsResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA9a"]
    read_only: Literal[True]
    reader_user_id: int
    source_user_id: int
    total: int
    counts: dict[str, int]
    kup1: list[HomeAssistantBuySignalItem]
    kup2: list[HomeAssistantBuySignalItem]
    kup3: list[HomeAssistantBuySignalItem]


class HomeAssistantPositionItem(StrictModel):
    ticker: str
    name: str
    market: str
    currency: str
    shares: float
    average_price: float
    current_price: float
    value_pln: float
    unrealized_pln: float
    return_pct: float
    position_weight_pct: float
    sector: str
    quote_time: str


class HomeAssistantPositionsResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA7b"]
    read_only: Literal[True]
    reader_user_id: int
    source_user_id: int
    positions: list[HomeAssistantPositionItem]


class HomeAssistantSensorItem(StrictModel):
    key: str
    name: str
    value: float | int
    unit: str
    precision: int


class HomeAssistantSensorsResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA5c"]
    read_only: Literal[True]
    reader_user_id: int
    source_user_id: int
    sensors: list[HomeAssistantSensorItem]


class HomeAssistantHealthResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA6b"]
    read_only: Literal[True]
    backend: Literal["online"]
    database: str
    version: str
    schema_version: int
    plugins: int


class HomeAssistantFreshnessSource(StrictModel):
    status: str
    finished_at: str
    scope: str = ""
    updated: int = 0
    targets: int = 0
    failed: int = 0
    failed_items: list[str] = []


class HomeAssistantFreshnessResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["inwestor-home-assistant"]
    foundation: Literal["HA6d"]
    read_only: Literal[True]
    full_update: HomeAssistantFreshnessSource
    quotes: HomeAssistantFreshnessSource
    gpw: HomeAssistantFreshnessSource
    usa: HomeAssistantFreshnessSource


class AuthSessionResponse(StrictModel):
    id: int
    user_id: int
    created_at: str
    expires_at: str
    last_seen_at: str
    revoked_at: str
    client_name: str
    remote_address: str
    user_agent: str
    revoked: bool
    current: bool = False


class AuthSessionListResponse(StrictModel):
    total: int
    items: list[AuthSessionResponse]


class AuthSessionMutationResponse(StrictModel):
    status: str
    session_id: int
    current_session_revoked: bool = False


class AuthLogoutAllResponse(StrictModel):
    status: Literal["logged_out_all"]
    revoked_count: int
    kept_current: bool


class AuthRotateResponse(StrictModel):
    status: Literal["rotated"]
    session: AuthSessionResponse



class UserCreateRequest(StrictModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=12, max_length=256)
    display_name: str = Field(default="", max_length=120)
    role: Literal["ADMIN", "USER", "READONLY"] = "USER"
    enabled: bool = True
    must_change_password: bool = True

class UserUpdateRequest(StrictModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Literal["ADMIN", "USER", "READONLY"] | None = None
    must_change_password: bool | None = None

class UserListResponse(StrictModel):
    total: int
    items: list[AuthUserResponse]

class UserMutationResponse(StrictModel):
    status: str
    user: AuthUserResponse

class AdminPasswordResetRequest(StrictModel):
    new_password: str = Field(min_length=12, max_length=256)

class OwnPasswordChangeRequest(StrictModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)

class PasswordChangedResponse(StrictModel):
    status: Literal["password_changed"]


class XTBOperationTypeResponse(StrictModel):
    name: str
    count: int


class XTBImportPreviewResponse(StrictModel):
    file: str
    size_bytes: int
    account_number: str
    account_type: str
    row_count: int
    trade_rows: int
    cash_rows: int
    operation_types: list[XTBOperationTypeResponse]
    warnings: list[str]
    ready: bool


class XTBImportOwnershipResponse(StrictModel):
    imports: int = 0
    trades: int = 0
    cash_operations: int = 0


class XTBImportResultResponse(StrictModel):
    file: str
    trades: int
    cash: int
    account_number: str
    account_type: str
    source_rows: int
    warnings: list[str]
    ownership: XTBImportOwnershipResponse = Field(
        default_factory=XTBImportOwnershipResponse
    )


class MarketDataTargetResponse(StrictModel):
    market: str
    count: int


class MarketDataStatusResponse(StrictModel):
    target_count: int
    quote_count: int
    fx_count: int
    last_quote_time: str
    last_fx_time: str
    targets_by_market: list[MarketDataTargetResponse]


class MarketDataRefreshRequest(StrictModel):
    scope: Literal["ALL", "GPW", "USA"] = "ALL"


class MarketDataRefreshResponse(StrictModel):
    scope: Literal["ALL", "GPW", "USA"]
    started_at: str
    finished_at: str
    duration_ms: int
    targets: int
    updated: int
    failed_count: int
    failed: list[str]
    manual_snapshots: int
    status: str = ""
    error: str = ""

class ScannerProfileResponse(StrictModel):
    name: str
    instrument_count: int

class ScannerProfilesResponse(StrictModel):
    profiles: list[ScannerProfileResponse]
    periods: list[str]

class ScannerItemResponse(StrictModel):
    ticker: str
    name: str
    market: str
    currency: str
    provider_ticker: str
    scan_time: str
    price: float
    ema20: float
    ema50: float
    ema200: float
    rsi: float
    macd: float
    macd_signal: float
    atr: float
    volume_ratio: float
    support: float
    resistance: float
    distance_support_pct: float
    upside_resistance_pct: float
    trend: str
    score: float
    scan_signal: str

class ScannerResultsResponse(StrictModel):
    items: list[ScannerItemResponse]
    total: int
    latest_scan_time: str

class ScannerRunRequest(StrictModel):
    profile: str = "Wszystkie"
    period: str = "1y"

class ScannerRunResponse(StrictModel):
    profile: str
    period: str
    scan_time: str
    duration_ms: int
    total: int
    success: int
    failed_count: int
    failed: list[str]
    items: list[ScannerItemResponse]

class FundamentalItemResponse(StrictModel):
    universe_id: int | None = None
    enabled: bool = True
    favorite: bool = False
    universe_source: str = ""
    ticker: str
    name: str
    market: str
    currency: str
    provider_ticker: str
    updated_at: str
    source: str
    fundamental_score: int
    fundamental_rating: str
    completeness_pct: int
    status: Literal["COMPLETE", "PARTIAL", "INSUFFICIENT"]
    pe: float | None = None
    pb: float | None = None
    ev_ebitda: float | None = None
    roe: float | None = None
    revenue_growth: float | None = None
    earnings_growth: float | None = None
    free_cash_flow: float | None = None
    current_price: float | None = None
    active_fair_value: float | None = None
    proposed_fair_value: float | None = None
    fair_value_confidence: int | None = None
    fair_value_status: str = "NONE"
    fair_value_proposal_id: int | None = None
    fair_value_created_at: str = ""
    potential_pct: float | None = None

class FundamentalListResponse(StrictModel):
    total: int
    items: list[FundamentalItemResponse]

class MarketIntelligenceStatusResponse(StrictModel):
    provider: str
    target_count: int
    cached_count: int
    complete_count: int
    pending_count: int
    last_update: str

class FundamentalRefreshResponse(StrictModel):
    updated: int
    failed_count: int = 0
    failed: list[str] = []
    total: int = 0
    finished_at: str
    item: FundamentalItemResponse | None = None


class FairValueModelResponse(StrictModel):
    model: str
    label: str
    fair_value: float
    weight: int
    details: str

class FairValueProposalResponse(StrictModel):
    id: int
    market: str
    ticker: str
    currency: str
    current_price: float | None = None
    proposed_fair_value: float
    confidence_score: int
    confidence_label: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    fair_value_low: float | None = None
    fair_value_high: float | None = None
    model_dispersion_pct: float | None = None
    status: Literal["PENDING", "APPROVED", "REJECTED"]
    models: list[FairValueModelResponse]
    warnings: list[str]
    fundamentals_updated_at: str
    created_at: str
    reviewed_at: str
    review_note: str

class FairValueListResponse(StrictModel):
    total: int
    items: list[FairValueProposalResponse]

class FairValueReviewRequest(StrictModel):
    action: Literal["APPROVE", "REJECT"]
    note: str = ""

class FairValueHistoryItemResponse(StrictModel):
    id: int
    proposal_id: int
    market: str
    ticker: str
    action: str
    fair_value: float
    created_at: str
    note: str

class FairValueHistoryResponse(StrictModel):
    total: int
    items: list[FairValueHistoryItemResponse]


class FairValueBatchRequest(StrictModel):
    mode: Literal["ALL", "MISSING"] = "MISSING"

class FairValueBatchIssueResponse(StrictModel):
    market: str
    ticker: str
    reason: str

class FairValueBatchResponse(StrictModel):
    mode: Literal["ALL", "MISSING"]
    total: int
    created_count: int
    skipped_count: int
    failed_count: int
    created: list[FairValueProposalResponse]
    skipped: list[FairValueBatchIssueResponse]
    failed: list[FairValueBatchIssueResponse]
    finished_at: str


class MarketIntelligenceUniverseCreateRequest(StrictModel):
    market: str
    ticker: str
    name: str = ""
    currency: str = ""
    provider_ticker: str = ""

class MarketIntelligenceUniverseUpdateRequest(StrictModel):
    name: str | None = None
    currency: str | None = None
    provider_ticker: str | None = None
    enabled: bool | None = None
    favorite: bool | None = None

class MarketIntelligenceUniverseItemResponse(StrictModel):
    id: int
    market: str
    ticker: str
    name: str
    currency: str
    provider_ticker: str
    enabled: bool
    favorite: bool
    source: str
    created_at: str
    updated_at: str

class MarketIntelligenceUniverseListResponse(StrictModel):
    total: int
    enabled_count: int
    items: list[MarketIntelligenceUniverseItemResponse]

class MarketIntelligenceUniverseImportRequest(StrictModel):
    source: Literal["PORTFOLIO","WATCHLIST","SCANNER","GROUP"]
    group: str = ""
    preview: bool = False

class MarketIntelligenceUniverseImportResponse(StrictModel):
    source: str
    group: str
    total: int
    new_count: int
    existing_count: int
    imported_count: int
    items: list[dict[str, Any]]

class MarketIntelligenceUniverseGroupsResponse(StrictModel):
    groups: list[str]



class FinancialStatementItemResponse(StrictModel):
    id: int
    market: str
    ticker: str
    period_end: str
    period_type: Literal["ANNUAL", "QUARTERLY"]
    fiscal_year: int | None = None
    fiscal_quarter: int | None = None
    currency: str = ""
    revenue: float | None = None
    ebitda: float | None = None
    ebit: float | None = None
    net_income: float | None = None
    eps: float | None = None
    operating_cash_flow: float | None = None
    free_cash_flow: float | None = None
    total_assets: float | None = None
    total_liabilities: float | None = None
    equity: float | None = None
    current_assets: float | None = None
    current_liabilities: float | None = None
    total_debt: float | None = None
    cash_and_cash_equivalents: float | None = None
    pretax_income: float | None = None
    tax_expense: float | None = None
    source: str
    reported_at: str | None = None
    created_at: str
    updated_at: str


    accounts_receivable: float | None = None
    gross_profit: float | None = None
    property_plant_equipment: float | None = None
    depreciation: float | None = None
    sga_expense: float | None = None
    income_from_continuing_operations: float | None = None
class FinancialStatementListResponse(StrictModel):
    total: int
    items: list[FinancialStatementItemResponse]


class FinancialStatementsStatusResponse(StrictModel):
    total: int
    instruments: int
    annual_count: int
    quarterly_count: int
    latest_report: str | None = None
    provider: str



class FinancialStatementSyncItemResponse(StrictModel):
    id: int | None = None
    market: str
    ticker: str
    provider: str
    status: Literal["OK", "ERROR"]
    fetched_count: int
    saved_count: int
    skipped_count: int
    error: str = ""
    started_at: str | None = None
    finished_at: str | None = None


class FinancialStatementImportOneResponse(StrictModel):
    market: str
    ticker: str
    provider: str
    fetched_count: int
    saved_count: int
    skipped_count: int
    status: Literal["OK", "ERROR"]
    error: str = ""


class FinancialStatementImportBatchResponse(StrictModel):
    targets: int
    successful: int
    failed: int
    saved_count: int
    items: list[FinancialStatementImportOneResponse]




class FinancialStatementCoverageBatchResponse(StrictModel):
    market: str = ""
    eligible_targets: int
    covered_targets: int
    already_covered: int = 0
    coverage_pct: float
    recently_checked: int
    retry_deferred: int
    completed_targets: int
    missing_targets: int
    pending_targets: int
    processed: int
    successful: int
    failed: int
    saved_count: int
    remaining: int
    items: list[FinancialStatementImportOneResponse]


class FinancialStatementSyncHistoryResponse(StrictModel):
    total: int
    items: list[FinancialStatementSyncItemResponse]


class FinancialStatementImportStatusResponse(StrictModel):
    last_sync: FinancialStatementSyncItemResponse | None = None
    successful_syncs: int
    failed_syncs: int



class FinancialRatioItemResponse(StrictModel):
    market: str
    ticker: str
    period_end: str
    period_type: Literal["ANNUAL", "QUARTERLY"]
    currency: str = ""
    source: str = ""
    roe_pct: float | None = None
    roa_pct: float | None = None
    roic_pct: float | None = None
    ebitda_margin_pct: float | None = None
    ebit_margin_pct: float | None = None
    net_margin_pct: float | None = None
    fcf_margin_pct: float | None = None
    debt_to_equity: float | None = None
    liabilities_to_equity: float | None = None
    liabilities_to_assets_pct: float | None = None
    current_ratio: float | None = None
    asset_turnover: float | None = None
    tax_rate_pct: float | None = None
    invested_capital: float | None = None
    nopat: float | None = None


class FinancialRatioHistoryResponse(StrictModel):
    total: int
    items: list[FinancialRatioItemResponse]


class FinancialRatioLatestResponse(StrictModel):
    market: str
    ticker: str
    period_type: str
    item: FinancialRatioItemResponse | None = None



class FinancialGrowthMetricResponse(StrictModel):
    metric: str
    label: str
    latest_value: float | None = None
    yoy_pct: float | None = None
    cagr_3y_pct: float | None = None
    cagr_5y_pct: float | None = None
    trend: Literal["UP", "SIDEWAYS", "DOWN"]
    consecutive_growth_periods: int


class FinancialGrowthSummaryResponse(StrictModel):
    market: str
    ticker: str
    period_type: str
    latest_period_end: str | None = None
    currency: str = ""
    metrics: list[FinancialGrowthMetricResponse]


class FinancialGrowthUniverseResponse(StrictModel):
    total: int
    items: list[FinancialGrowthSummaryResponse]


class FinancialGrowthHistoryItemResponse(StrictModel):
    period_end: str
    fiscal_year: int | None = None
    fiscal_quarter: int | None = None
    value: float | None = None
    yoy_pct: float | None = None


class FinancialGrowthHistoryResponse(StrictModel):
    market: str
    ticker: str
    metric: str
    period_type: str
    total: int
    items: list[FinancialGrowthHistoryItemResponse]



class DCFAssumptionsRequest(StrictModel):
    forecast_years: int = Field(default=10, ge=1, le=20)
    forecast_growth_pct: float | None = Field(default=None, ge=-20.0, le=40.0)
    wacc_pct: float = Field(default=10.0, gt=0.0, le=50.0)
    terminal_growth_pct: float = Field(default=2.5, ge=-5.0, le=10.0)
    margin_of_safety_pct: float = Field(default=20.0, ge=0.0, lt=100.0)


class DCFForecastItemResponse(StrictModel):
    year: int
    free_cash_flow: float
    discount_factor: float
    present_value: float


class DCFValuationResponse(StrictModel):
    market: str
    ticker: str
    currency: str = ""
    period_end: str
    base_free_cash_flow: float
    total_debt: float
    cash_and_cash_equivalents: float
    shares_outstanding: float | None = None
    shares_source: str = ""
    current_price: float | None = None
    growth_source: str
    assumptions: dict[str, Any]
    forecast: list[DCFForecastItemResponse]
    terminal_value: float
    terminal_present_value: float
    enterprise_value: float
    net_debt: float
    equity_value: float
    intrinsic_value_per_share: float | None = None
    margin_of_safety_value_per_share: float | None = None
    upside_pct: float | None = None
    warnings: list[str]



class ComparableModelResponse(StrictModel):
    model: str
    label: str
    weight: int
    peer_source: Literal["SECTOR", "MARKET"]
    peer_count: int
    current_multiple: float | None = None
    target_p25: float
    target_median: float
    target_p75: float
    bear_value: float
    base_value: float
    bull_value: float
    confidence_score: int


class ComparableSkippedResponse(StrictModel):
    model: str
    reason: str


class ComparableValuationResponse(StrictModel):
    market: str
    ticker: str
    currency: str = ""
    sector: str = ""
    peer_source: Literal["SECTOR", "MARKET"]
    peer_universe_count: int
    current_price: float
    bear_value: float
    base_value: float
    bull_value: float
    upside_pct: float
    confidence_score: int
    models: list[ComparableModelResponse]
    skipped: list[ComparableSkippedResponse]
    warnings: list[str]

class FinancialHealthDriverResponse(StrictModel):
    model: str
    normalized_score: float
    weight: float
    weighted_contribution: float


class FinancialHealthRiskFlagResponse(StrictModel):
    code: str
    severity: Literal["INFO", "WARNING", "HIGH", "CRITICAL"]
    title: str
    explanation: str
    source: str
    value: Any | None = None


class FinancialHealthSnapshotResponse(StrictModel):
    market: str
    ticker: str
    score: float | None = None
    rating: Literal["EXCELLENT", "GOOD", "WATCH", "RISK", "DISTRESS", "INCOMPLETE"]
    confidence_pct: float
    complete: bool
    highest_severity: Literal["INFO", "WARNING", "HIGH", "CRITICAL"]
    risk_flag_count: int
    risk_flags: list[FinancialHealthRiskFlagResponse]
    drivers: list[FinancialHealthDriverResponse]
    positive_drivers: list[FinancialHealthDriverResponse]
    negative_drivers: list[FinancialHealthDriverResponse]
    strongest_driver: FinancialHealthDriverResponse | None = None
    weakest_driver: FinancialHealthDriverResponse | None = None
    summary: str

class PortfolioFinancialHealthDistributionResponse(StrictModel):
    EXCELLENT: int
    GOOD: int
    WATCH: int
    RISK: int
    DISTRESS: int
    INCOMPLETE: int


class PortfolioFinancialHealthItemResponse(StrictModel):
    market: str
    ticker: str
    name: str
    value_pln: float
    portfolio_weight_pct: float
    score: float | None = None
    rating: Literal["EXCELLENT", "GOOD", "WATCH", "RISK", "DISTRESS", "INCOMPLETE"]
    confidence_pct: float
    highest_severity: Literal["INFO", "WARNING", "HIGH", "CRITICAL"]
    risk_flag_count: int
    summary: str


class PortfolioFinancialHealthRiskFlagResponse(StrictModel):
    market: str
    ticker: str
    name: str
    portfolio_weight_pct: float
    code: str
    severity: Literal["INFO", "WARNING", "HIGH", "CRITICAL"]
    title: str
    explanation: str
    source: str


class PortfolioFinancialHealthUnavailableResponse(StrictModel):
    market: str
    ticker: str
    name: str
    value_pln: float
    reason: str


class PortfolioFinancialHealthResponse(StrictModel):
    portfolio_value_pln: float
    position_count: int
    scored_position_count: int
    unavailable_position_count: int
    weighted_average_score: float | None = None
    coverage_pct: float
    distribution: PortfolioFinancialHealthDistributionResponse
    ranking: list[PortfolioFinancialHealthItemResponse]
    top_risk_flags: list[PortfolioFinancialHealthRiskFlagResponse]
    risk_flag_count: int
    unavailable: list[PortfolioFinancialHealthUnavailableResponse]


class CashReserveSettingResponse(StrictModel):
    min_cash_reserve_pct: float
    deployable_pct: float


class CashReserveSettingUpdateRequest(StrictModel):
    min_cash_reserve_pct: float


class CompositeRatingComponentResponse(StrictModel):
    name: Literal["VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"]
    available: bool
    raw_score: float | None = None
    normalized_score: float | None = None
    configured_weight: float
    effective_weight: float
    weighted_contribution: float | None = None
    confidence_pct: float | None = None
    source: str | None = None
    explanation: str | None = None


class CompositeRatingEngineErrorResponse(StrictModel):
    component: str
    error: str


class CompositeRatingEngineStatusResponse(StrictModel):
    valuation: bool
    financial_health: bool
    growth: bool
    piotroski: bool
    altman: bool
    beneish: bool
    ratios: bool





class CompositeRatingRankingItemResponse(StrictModel):
    market: str
    ticker: str
    name: str = ""
    score: float | None = None
    rating: str
    coverage_pct: float
    confidence_pct: float
    data_quality_status: str = "INSUFFICIENT"
    data_quality_label: str = "NIEWYSTARCZAJĄCE"
    data_quality_reason: str = ""
    decision_ready: bool = False
    hard_financial_risk: bool = False
    available_components: int
    total_components: int
    valuation_score: float | None = None
    financial_health_score: float | None = None
    growth_score: float | None = None
    quality_score: float | None = None
    data_quality_status: str = "INSUFFICIENT"
    data_quality_label: str = "NIEWYSTARCZAJĄCE"
    data_quality_reason: str = ""
    decision_ready: bool = False

class CompositeRatingRankingErrorResponse(StrictModel):
    market: str
    ticker: str
    error: str

class CompositeRatingRankingResponse(StrictModel):
    items: list[CompositeRatingRankingItemResponse]
    count: int
    universe_count: int
    error_count: int
    errors: list[CompositeRatingRankingErrorResponse]
    min_coverage_pct: float
    limit: int

class CompositeRatingDiagnosticResponse(StrictModel):
    component: Literal["VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"]
    status: Literal["AVAILABLE", "MISSING", "ERROR"]
    available: bool
    message: str
    action: str | None = None
    source: str | None = None


class CompositeRatingRecencyContextResponse(StrictModel):
    quote_time: str = ""
    fundamentals_updated_at: str = ""
    fair_value_created_at: str = ""


class CompositeRatingResponse(StrictModel):
    valuation_context: dict[str, object] | None = None
    recency_context: CompositeRatingRecencyContextResponse | None = None
    market: str
    ticker: str
    score: float | None = None
    rating: Literal["STRONG_BUY", "BUY", "HOLD", "REDUCE", "SELL", "INCOMPLETE"]
    coverage_pct: float
    confidence_pct: float
    complete: bool
    available_components: int
    total_components: int
    components: list[CompositeRatingComponentResponse]
    weights: dict[str, float]
    errors: list[CompositeRatingEngineErrorResponse]
    diagnostics: list[CompositeRatingDiagnosticResponse] = []
    engine_status: CompositeRatingEngineStatusResponse

class CompositeRatingPriorityItemResponse(CompositeRatingRankingItemResponse):
    priority_action: str
    priority_reason: str

class CompositeRatingPriorityCountsResponse(StrictModel):
    TOP_PICK: int
    WATCH: int
    WAIT: int
    AVOID: int

class CompositeRatingPriorityResponse(StrictModel):
    items: list[CompositeRatingPriorityItemResponse]
    count: int
    universe_count: int
    error_count: int
    errors: list[CompositeRatingRankingErrorResponse]
    min_coverage_pct: float
    limit: int
    counts: CompositeRatingPriorityCountsResponse


class CompositeActionQueueItemResponse(StrictModel):
    market: str
    ticker: str
    name: str = ""
    priority_action: str
    queue_action: str
    queue_rank: int
    score: float | None = None
    coverage_pct: float
    confidence_pct: float
    data_quality_status: str = "INSUFFICIENT"
    data_quality_label: str = "NIEWYSTARCZAJĄCE"
    data_quality_reason: str = ""
    decision_ready: bool = False
    financial_health_score: float | None = None
    growth_score: float | None = None
    quality_score: float | None = None
    reason: str


class CompositeActionQueueCountsResponse(StrictModel):
    ANALYZE_NOW: int
    REVIEW: int
    MONITOR: int
    SKIP: int


class CompositeActionQueueResponse(StrictModel):
    items: list[CompositeActionQueueItemResponse]
    count: int
    source_count: int
    source_universe_count: int
    error_count: int
    counts: CompositeActionQueueCountsResponse
    limit: int
    include_avoid: bool
    automatic_trading: bool


class CompositeDecisionComponentResponse(StrictModel):
    name: str
    score: float | None = None
    confidence_pct: float | None = None
    available: bool


class DecisionEvidenceItemResponse(StrictModel):
    code: str
    category: str
    label: str
    value: float | str | None = None
    confidence_pct: float | None = None
    available: bool
    direction: str
    reason: str = ""


class DecisionHistoryChangeResponse(StrictModel):
    field: str
    label: str
    before: Any = None
    after: Any = None


class DecisionHistoryTimelineItemResponse(StrictModel):
    id: int
    created_at: str
    fingerprint: str
    priority_action: str = "WAIT"
    decision_confidence_score: float = 0.0
    evidence_quality: str = "INSUFFICIENT"
    valuation_alignment: str = "NEUTRAL"
    final_quality_status: str = "CAUTION"
    monitoring_status: str = "MONITOR"
    monitoring_urgency: str = "NORMAL"
    decision_ready: bool = False
    hard_financial_risk: bool = False
    change_status: str = "NO_BASELINE"
    change_summary: str = ""
    changes: list[DecisionHistoryChangeResponse] = []


class DecisionRecheckRecordRequest(StrictModel):
    action_code: str = "REFRESH"
    action_label: str = "Odśwież dane"
    changed: bool = False
    before: dict[str, Any] = {}
    after: dict[str, Any] = {}
    changes: list[str] = []


class DecisionRecheckHistoryItemResponse(StrictModel):
    id: int
    action_code: str
    action_label: str
    changed: bool = False
    before: dict[str, Any] = {}
    after: dict[str, Any] = {}
    changes: list[str] = []
    created_at: str


class DecisionHistoryTimelineResponse(StrictModel):
    market: str
    ticker: str
    count: int = 0
    has_history: bool = False
    items: list[DecisionHistoryTimelineItemResponse] = []
    rechecks: list[DecisionRecheckHistoryItemResponse] = []


class CompositeDecisionDetailsResponse(StrictModel):
    historical_context: dict[str, Any] = {}

    data_quality_status: str = "UNKNOWN"
    data_quality_label: str = ""
    data_quality_reason: str = ""
    decision_ready: bool = False
    hard_financial_risk: bool = False
    decision_freshness_status: str = "PARTIAL"
    decision_freshness_label: str = "NIEPEŁNA ŚWIEŻOŚĆ"
    decision_freshness_summary: str = ""
    decision_freshness_recheck_required: bool = False
    decision_freshness_sources: list[dict[str, Any]] = []
    decision_trust_status: str = "LIMITED"
    decision_trust_label: str = "WYMAGA WERYFIKACJI"
    decision_trust_summary: str = ""
    decision_trusted_for_action: bool = False
    decision_trust_action: str = "VERIFY_MISSING_TIMESTAMPS"
    decision_trust_reasons: list[str] = []
    decision_refresh_status: str = "VERIFY_REQUIRED"
    decision_refresh_label: str = "ZWERYFIKUJ DANE"
    decision_refresh_summary: str = ""
    decision_refresh_actions: list[dict[str, Any]] = []
    decision_refresh_recheck_after_updates: bool = False
    current_price: float | None = None
    fair_value: float | None = None
    evidence_quality: str = "INSUFFICIENT"
    positive_evidence: list[DecisionEvidenceItemResponse] = []
    negative_evidence: list[DecisionEvidenceItemResponse] = []
    neutral_evidence: list[DecisionEvidenceItemResponse] = []
    missing_evidence: list[DecisionEvidenceItemResponse] = []
    portfolio_constraint: str = "UNKNOWN"
    portfolio_constraint_reason: str = ""
    market_state: str = "UNKNOWN"
    market_breadth_state: str = "UNKNOWN"
    decision_confidence_limiting_factors: list[str] = []
    decision_confidence_summary: str = ""
    decision_confidence_label: str = "BARDZO NISKIE"
    decision_confidence_level: str = "VERY_LOW"
    decision_confidence_score: float = 0.0
    decision_confidence_valuation_alignment: str = "NEUTRAL"
    final_decision_quality_status: str = "CAUTION"
    final_decision_quality_label: str = "OSTROŻNOŚĆ"
    final_decision_quality_summary: str = ""
    final_decision_contradictions: list[str] = []
    final_decision_risk_flags: list[str] = []
    final_decision_quality_recommendation: str = ""
    decision_explanation_headline: str = ""
    decision_explanation_summary: str = ""
    decision_explanation_pros: list[str] = []
    decision_explanation_risks: list[str] = []
    decision_explanation_fair_value: str = ""
    decision_explanation_confidence: str = ""
    decision_explanation_quality_status: str = "CAUTION"
    decision_explanation_action: str = ""
    decision_actionability_status: str = "WAIT_FOR_TRIGGER"
    decision_actionability_summary: str = ""
    decision_next_action: str = ""
    decision_watch_for: list[str] = []
    decision_upgrade_triggers: list[str] = []
    decision_downgrade_triggers: list[str] = []
    decision_actionability_action: str = ""
    decision_monitoring_status: str = "MONITOR"
    decision_monitoring_urgency: str = "NORMAL"
    decision_monitoring_summary: str = ""
    decision_change_triggers: list[dict[str, str]] = []
    decision_recheck_required: bool = False
    decision_snapshot_version: int = 1
    decision_snapshot_fingerprint: str = ""
    decision_change_status: str = "NO_BASELINE"
    decision_change_summary: str = ""
    decision_changed: bool = False
    decision_changes: list[dict[str, Any]] = []
    decision_snapshot_persisted: bool = False
    decision_snapshot_history_count: int = 0
    decision_snapshot_baseline_at: str | None = None
    conviction_limiting_factors: list[str] = []
    conviction_valuation_support: float = 0.0
    conviction_agreement_pct: float = 0.0
    conviction_summary: str = ""
    conviction_label: str = "BARDZO NISKIE"
    conviction_level: str = "VERY_LOW"
    conviction_score: float = 0.0
    valuation_summary: str = ""
    valuation_label: str = "BRAK WYCENY"
    valuation_signal: str = "UNKNOWN"
    valuation_source: str = ""
    valuation_confidence_pct: float | None = None
    valuation_potential_pct: float | None = None
    market: str
    ticker: str
    score: float | None = None
    rating: str
    coverage_pct: float
    confidence_pct: float
    available_components: int
    total_components: int
    priority_action: str
    priority_label: str = ""
    priority_reason: str
    queue_action: str
    queue_label: str = ""
    decision_summary: str = ""
    decision_reason: str = ""
    risk_summary: str = ""
    next_step: str = ""
    components: list[CompositeDecisionComponentResponse]
    strengths: list[str]
    weaknesses: list[str]
    follow_up: list[str]
    diagnostics: list[dict[str, Any]]
    automatic_trading: bool
