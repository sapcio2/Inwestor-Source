
import numpy as np, pandas as pd, yfinance as yf
from app.market.quotes import provider_ticker

def download_history(symbol,period="1y"):
    df=yf.download(symbol,period=period,interval="1d",auto_adjust=False,progress=False,threads=False)
    if df.empty:
        raise ValueError(f"Brak danych historycznych dla {symbol}")
    if isinstance(df.columns,pd.MultiIndex):
        df.columns=df.columns.get_level_values(0)
    return df.dropna(subset=["Close"]).copy()

def add_indicators(df):
    out=df.copy()
    out["EMA20"]=out["Close"].ewm(span=20,adjust=False).mean()
    out["EMA50"]=out["Close"].ewm(span=50,adjust=False).mean()
    out["EMA200"]=out["Close"].ewm(span=200,adjust=False).mean()
    delta=out["Close"].diff()
    gain=delta.clip(lower=0).rolling(14).mean()
    loss=(-delta.clip(upper=0)).rolling(14).mean()
    rs=gain/loss.replace(0,np.nan)
    out["RSI14"]=100-(100/(1+rs))
    ema12=out["Close"].ewm(span=12,adjust=False).mean()
    ema26=out["Close"].ewm(span=26,adjust=False).mean()
    out["MACD"]=ema12-ema26
    out["MACD_SIGNAL"]=out["MACD"].ewm(span=9,adjust=False).mean()
    prev=out["Close"].shift(1)
    tr=pd.concat([
        out["High"]-out["Low"],
        (out["High"]-prev).abs(),
        (out["Low"]-prev).abs()
    ],axis=1).max(axis=1)
    out["ATR14"]=tr.rolling(14).mean()
    return out

def support_resistance(df,window=5,lookback=120):
    recent=df.tail(lookback)
    lows=[]; highs=[]
    for i in range(window,len(recent)-window):
        low=float(recent["Low"].iloc[i]); high=float(recent["High"].iloc[i])
        if low==float(recent["Low"].iloc[i-window:i+window+1].min()):
            lows.append(low)
        if high==float(recent["High"].iloc[i-window:i+window+1].max()):
            highs.append(high)
    current=float(recent["Close"].iloc[-1])
    supports=sorted({round(x,4) for x in lows if x<current},reverse=True)[:3]
    resistances=sorted({round(x,4) for x in highs if x>current})[:3]
    return supports,resistances

def summary(df):
    last=df.iloc[-1]
    supports,resistances=support_resistance(df)
    close=float(last["Close"]); e20=float(last["EMA20"]); e50=float(last["EMA50"]); e200=float(last["EMA200"])
    trend="WZROSTOWY" if close>e20>e50>e200 else "SPADKOWY" if close<e20<e50<e200 else "MIESZANY"
    return {
        "close":close,"ema20":e20,"ema50":e50,"ema200":e200,
        "rsi":float(last["RSI14"]) if pd.notna(last["RSI14"]) else 0.0,
        "macd":float(last["MACD"]) if pd.notna(last["MACD"]) else 0.0,
        "atr":float(last["ATR14"]) if pd.notna(last["ATR14"]) else 0.0,
        "trend":trend,"supports":supports,"resistances":resistances
    }
