from __future__ import annotations
from typing import Any

def load_composite_rating_targets(conn, *, market: str | None = None) -> list[dict[str, Any]]:
    sql="""
      SELECT UPPER(COALESCE(market,'')), UPPER(COALESCE(ticker,'')), COALESCE(name,'')
      FROM market_intelligence_universe
      WHERE COALESCE(enabled,1)=1 AND TRIM(COALESCE(market,''))<>'' AND TRIM(COALESCE(ticker,''))<>''
    """
    params=[]
    if market:
        sql += " AND UPPER(market)=UPPER(?)"; params.append(str(market).strip())
    sql += " ORDER BY market,ticker"
    return [{"market":str(r[0]).strip().upper(),"ticker":str(r[1]).strip().upper(),"name":str(r[2] or '').strip()} for r in conn.execute(sql,params).fetchall()]
