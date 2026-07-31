from __future__ import annotations

from datetime import datetime
import json
import math
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf


def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def _prepare_history(symbol: str, period: str) -> pd.DataFrame:
    data = yf.download(
        symbol,
        period=period,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if data.empty:
        raise ValueError(f"Brak danych historycznych dla {symbol}.")
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    data = data.dropna(subset=["Close"]).copy()
    if len(data) < 80:
        raise ValueError("Za mało danych do wykonania backtestu.")

    data["EMA20"] = data["Close"].ewm(span=20, adjust=False).mean()
    data["EMA50"] = data["Close"].ewm(span=50, adjust=False).mean()
    data["EMA200"] = data["Close"].ewm(span=200, adjust=False).mean()
    data["RSI14"] = _rsi(data["Close"], 14)

    ema12 = data["Close"].ewm(span=12, adjust=False).mean()
    ema26 = data["Close"].ewm(span=26, adjust=False).mean()
    data["MACD"] = ema12 - ema26
    data["MACD_SIGNAL"] = data["MACD"].ewm(span=9, adjust=False).mean()
    data["VOL20"] = data["Volume"].rolling(20).mean()

    return data.dropna().copy()


def _provider_symbol(
    connection: sqlite3.Connection,
    ticker: str,
    market: str = "",
) -> tuple[str, str]:
    normalized_market = str(market or "").strip().upper()
    row = connection.execute(
        """
        SELECT provider_ticker,name
        FROM scanner_results
        WHERE UPPER(ticker)=UPPER(?)
          AND (
                UPPER(market)=?
                OR (
                    ?=''
                    AND (
                        SELECT COUNT(*)
                        FROM scanner_results collision
                        WHERE UPPER(collision.ticker)=UPPER(?)
                    )=1
                )
          )
        """,
        (
            ticker,
            normalized_market,
            normalized_market,
            ticker,
        ),
    ).fetchone()
    if row and row["provider_ticker"]:
        return row["provider_ticker"], row["name"]

    row = connection.execute(
        """
        SELECT ticker_full,name,market
        FROM instruments
        WHERE ticker=?
        """,
        (ticker,),
    ).fetchone()
    if row:
        if row["market"] == "GPW":
            return f"{ticker}.WA", row["name"]
        if row["market"] == "USA":
            return ticker, row["name"]
        if row["market"] == "XETRA":
            return f"{ticker}.DE", row["name"]
        return ticker, row["name"]

    row = connection.execute(
        "SELECT name,market FROM watchlist WHERE ticker=?",
        (ticker,),
    ).fetchone()
    if row:
        symbol = f"{ticker}.WA" if row["market"] == "GPW" else ticker
        return symbol, row["name"]

    raise ValueError("Nie znaleziono instrumentu.")


def available_tickers(connection: sqlite3.Connection) -> list[dict[str, str]]:
    items: dict[str, dict[str, str]] = {}
    for table in ("instruments", "watchlist", "scanner_results"):
        try:
            rows = connection.execute(
                f"SELECT ticker,name FROM {table}"
            ).fetchall()
        except sqlite3.OperationalError:
            continue
        for row in rows:
            items.setdefault(
                row["ticker"],
                {"ticker": row["ticker"], "name": row["name"]},
            )
    return sorted(items.values(), key=lambda row: (row["name"], row["ticker"]))


def _entry_signal(row: pd.Series, strategy: str) -> bool:
    if strategy == "EMA20/50 + RSI":
        return (
            row["Close"] > row["EMA20"]
            and row["EMA20"] > row["EMA50"]
            and 35 <= row["RSI14"] <= 62
        )
    if strategy == "MACD + EMA200":
        return (
            row["Close"] > row["EMA200"]
            and row["MACD"] > row["MACD_SIGNAL"]
        )
    if strategy == "RSI wyprzedanie":
        return row["RSI14"] < 32
    if strategy == "Trend EMA20/50/200":
        return (
            row["Close"] > row["EMA20"]
            and row["EMA20"] > row["EMA50"]
            and row["EMA50"] > row["EMA200"]
        )
    return False


def _exit_signal(row: pd.Series, strategy: str) -> bool:
    if strategy == "EMA20/50 + RSI":
        return row["Close"] < row["EMA20"] or row["RSI14"] > 72
    if strategy == "MACD + EMA200":
        return (
            row["Close"] < row["EMA200"]
            or row["MACD"] < row["MACD_SIGNAL"]
        )
    if strategy == "RSI wyprzedanie":
        return row["RSI14"] > 55
    if strategy == "Trend EMA20/50/200":
        return row["Close"] < row["EMA50"]
    return False


def run_backtest(
    connection: sqlite3.Connection,
    ticker: str,
    strategy: str,
    period: str,
    initial_capital: float,
    position_size_pct: float,
    stop_loss_pct: float,
    take_profit_pct: float,
    commission_pct: float,
    market: str = "",
) -> dict[str, Any]:
    symbol, name = _provider_symbol(
        connection,
        ticker,
        market,
    )
    frame = _prepare_history(symbol, period)

    cash = float(initial_capital)
    shares = 0
    entry_price = 0.0
    entry_date = None
    equity_curve = []
    trades: list[dict[str, Any]] = []
    total_commission = 0.0

    for index, (timestamp, row) in enumerate(frame.iterrows()):
        close = float(row["Close"])

        if shares == 0:
            if _entry_signal(row, strategy):
                allocation = cash * position_size_pct / 100.0
                gross_shares = math.floor(allocation / close)
                if gross_shares <= 0:
                    equity_curve.append((timestamp, cash))
                    continue

                gross_value = gross_shares * close
                commission = gross_value * commission_pct / 100.0
                if gross_value + commission > cash:
                    gross_shares = math.floor(
                        cash / (close * (1 + commission_pct / 100.0))
                    )
                    gross_value = gross_shares * close
                    commission = gross_value * commission_pct / 100.0

                if gross_shares > 0:
                    shares = gross_shares
                    cash -= gross_value + commission
                    total_commission += commission
                    entry_price = close
                    entry_date = timestamp
        else:
            stop_price = entry_price * (1 - stop_loss_pct / 100.0)
            take_price = entry_price * (1 + take_profit_pct / 100.0)
            exit_reason = None

            if stop_loss_pct > 0 and close <= stop_price:
                exit_reason = "STOP LOSS"
            elif take_profit_pct > 0 and close >= take_price:
                exit_reason = "TAKE PROFIT"
            elif _exit_signal(row, strategy):
                exit_reason = "SYGNAŁ WYJŚCIA"

            if exit_reason:
                gross_value = shares * close
                commission = gross_value * commission_pct / 100.0
                proceeds = gross_value - commission
                cash += proceeds
                total_commission += commission

                entry_value = shares * entry_price
                profit = proceeds - entry_value
                return_pct = (
                    (close / entry_price - 1) * 100 if entry_price > 0 else 0
                )
                trades.append(
                    {
                        "entry_date": str(entry_date.date()),
                        "exit_date": str(timestamp.date()),
                        "entry_price": entry_price,
                        "exit_price": close,
                        "shares": shares,
                        "profit": profit,
                        "return_pct": return_pct,
                        "reason": exit_reason,
                        "holding_days": (
                            timestamp.date() - entry_date.date()
                        ).days,
                    }
                )

                shares = 0
                entry_price = 0.0
                entry_date = None

        equity = cash + shares * close
        equity_curve.append((timestamp, equity))

    # Close any remaining position at the final price.
    if shares > 0:
        final_timestamp = frame.index[-1]
        final_close = float(frame.iloc[-1]["Close"])
        gross_value = shares * final_close
        commission = gross_value * commission_pct / 100.0
        proceeds = gross_value - commission
        cash += proceeds
        total_commission += commission

        entry_value = shares * entry_price
        profit = proceeds - entry_value
        trades.append(
            {
                "entry_date": str(entry_date.date()),
                "exit_date": str(final_timestamp.date()),
                "entry_price": entry_price,
                "exit_price": final_close,
                "shares": shares,
                "profit": profit,
                "return_pct": (
                    (final_close / entry_price - 1) * 100
                    if entry_price > 0 else 0
                ),
                "reason": "KONIEC TESTU",
                "holding_days": (
                    final_timestamp.date() - entry_date.date()
                ).days,
            }
        )
        shares = 0
        equity_curve.append((final_timestamp, cash))

    final_value = cash
    total_return_pct = (final_value / initial_capital - 1) * 100

    first_close = float(frame.iloc[0]["Close"])
    last_close = float(frame.iloc[-1]["Close"])
    buy_hold_pct = (last_close / first_close - 1) * 100

    wins = [trade for trade in trades if trade["profit"] > 0]
    losses = [trade for trade in trades if trade["profit"] <= 0]
    win_rate = len(wins) / len(trades) * 100 if trades else 0.0
    avg_trade = (
        sum(trade["return_pct"] for trade in trades) / len(trades)
        if trades else 0.0
    )
    avg_win = (
        sum(trade["return_pct"] for trade in wins) / len(wins)
        if wins else 0.0
    )
    avg_loss = (
        sum(trade["return_pct"] for trade in losses) / len(losses)
        if losses else 0.0
    )

    equity_series = pd.Series(
        [value for _, value in equity_curve],
        index=[timestamp for timestamp, _ in equity_curve],
        dtype=float,
    )
    rolling_max = equity_series.cummax()
    drawdown = (equity_series / rolling_max - 1) * 100
    max_drawdown = float(drawdown.min()) if not drawdown.empty else 0.0

    daily_returns = equity_series.pct_change().dropna()
    if len(daily_returns) > 1 and daily_returns.std() > 0:
        sharpe = float(
            daily_returns.mean() / daily_returns.std() * np.sqrt(252)
        )
    else:
        sharpe = 0.0

    exposure_days = sum(trade["holding_days"] for trade in trades)
    test_days = max(
        1, (frame.index[-1].date() - frame.index[0].date()).days
    )
    exposure_pct = min(100.0, exposure_days / test_days * 100)

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "ticker": ticker,
        "name": name,
        "symbol": symbol,
        "strategy": strategy,
        "period": period,
        "initial_capital": initial_capital,
        "position_size_pct": position_size_pct,
        "stop_loss_pct": stop_loss_pct,
        "take_profit_pct": take_profit_pct,
        "commission_pct": commission_pct,
        "final_value": final_value,
        "total_return_pct": total_return_pct,
        "buy_hold_pct": buy_hold_pct,
        "excess_return_pct": total_return_pct - buy_hold_pct,
        "trade_count": len(trades),
        "win_count": len(wins),
        "loss_count": len(losses),
        "win_rate_pct": win_rate,
        "average_trade_pct": avg_trade,
        "average_win_pct": avg_win,
        "average_loss_pct": avg_loss,
        "max_drawdown_pct": max_drawdown,
        "sharpe_ratio": sharpe,
        "exposure_pct": exposure_pct,
        "total_commission": total_commission,
        "trades": trades,
        "equity_curve": [
            {
                "date": str(timestamp.date()),
                "value": float(value),
            }
            for timestamp, value in equity_curve
        ],
    }


def save_backtest(
    connection: sqlite3.Connection,
    result: dict[str, Any],
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO backtest_runs(
            created_at,ticker,company_name,strategy,period,
            initial_capital,final_value,total_return_pct,buy_hold_pct,
            excess_return_pct,trade_count,win_rate_pct,max_drawdown_pct,
            sharpe_ratio,result_json
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            result["created_at"],
            result["ticker"],
            result["name"],
            result["strategy"],
            result["period"],
            result["initial_capital"],
            result["final_value"],
            result["total_return_pct"],
            result["buy_hold_pct"],
            result["excess_return_pct"],
            result["trade_count"],
            result["win_rate_pct"],
            result["max_drawdown_pct"],
            result["sharpe_ratio"],
            json.dumps(result, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def backtest_history(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT id,created_at,ticker,company_name,strategy,period,
               total_return_pct,buy_hold_pct,trade_count,win_rate_pct,
               max_drawdown_pct,sharpe_ratio,result_json
        FROM backtest_runs
        ORDER BY created_at DESC
        LIMIT 200
        """
    ).fetchall()
