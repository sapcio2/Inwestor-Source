from app.core.services.order_side import OrderSide


def calculate_positions(conn, user_id=None):
    if user_id is None:
        rows=conn.execute("""
            SELECT t.id,t.trade_time,t.side,t.ticker,t.quantity,t.price,t.fee,
                   t.account_number,t.account_type,
                   i.ticker_full,i.name,i.market,i.currency
            FROM trades t
            JOIN instruments i ON i.ticker=t.ticker
            ORDER BY t.account_number,t.ticker,t.trade_time,t.id
        """).fetchall()
    else:
        rows=conn.execute("""
            SELECT t.id,t.trade_time,t.side,t.ticker,t.quantity,t.price,t.fee,
                   t.account_number,t.account_type,
                   i.ticker_full,i.name,i.market,i.currency
            FROM trades t
            JOIN trade_owners o ON o.trade_id=t.id AND o.user_id=?
            JOIN instruments i ON i.ticker=t.ticker
            ORDER BY t.account_number,t.ticker,t.trade_time,t.id
        """, (int(user_id),)).fetchall()
    state={}
    for tr in rows:
        key=(tr["account_number"],tr["ticker"])
        p=state.setdefault(key,{
            "account_number":tr["account_number"],"account_type":tr["account_type"],
            "ticker":tr["ticker"],"ticker_full":tr["ticker_full"],"name":tr["name"],
            "market":tr["market"],"currency":tr["currency"],
            "shares":0.0,"cost":0.0,"realized_result":0.0
        })
        shares=float(p["shares"]); cost=float(p["cost"])
        qty=float(tr["quantity"]); price=float(tr["price"]); fee=abs(float(tr["fee"]))
        if tr["side"] == OrderSide.BUY:
            p["shares"]=shares+qty
            p["cost"]=cost+qty*price+fee
        elif shares>0:
            sold=min(qty,shares)
            avg=cost/shares
            removed=sold*avg
            p["shares"]=shares-sold
            p["cost"]=max(0.0,cost-removed)
            p["realized_result"] += sold*price-fee-removed
    result=[]
    for p in state.values():
        if p["shares"]<=1e-9:
            continue
        p["avg_price"]=p["cost"]/p["shares"]
        result.append(p)
    return result

def fx_rates(conn):
    rates={"PLN":1.0,"USD":0.0,"EUR":0.0}
    for r in conn.execute("SELECT pair,rate FROM fx_rates"):
        if r["pair"]=="USDPLN": rates["USD"]=float(r["rate"])
        elif r["pair"]=="EURPLN": rates["EUR"]=float(r["rate"])
    return rates

def valued_positions(conn, user_id=None):
    rates=fx_rates(conn)
    quotes={r["ticker"]:r for r in conn.execute("SELECT * FROM quotes")}
    fundamentals={
        (
            str(r["market"] or "").strip().upper(),
            str(r["ticker"] or "").strip().upper(),
        ): r
        for r in conn.execute(
            """
            SELECT ticker,market,sector
            FROM fundamentals
            """
        )
    }
    metadata={
        str(r["ticker"] or "").strip().upper(): r
        for r in conn.execute(
            """
            SELECT ticker,sector,liquidity_risk
            FROM company_metadata
            """
        )
    }
    out=[]
    for p in calculate_positions(conn, user_id=user_id):
        q=quotes.get(p["ticker"])
        price=float(q["price"]) if q else 0.0
        fx=rates.get(p["currency"],0.0)
        native_value=p["shares"]*price if price else 0.0
        native_cost=p["shares"]*p["avg_price"]
        value_pln=native_value*fx if fx else 0.0
        cost_pln=native_cost*fx if fx else 0.0
        ticker_key=str(p["ticker"] or "").strip().upper()
        market_key=str(p["market"] or "").strip().upper()
        meta=metadata.get(ticker_key)
        fundamental=fundamentals.get((market_key,ticker_key))

        fundamental_sector=(
            str(fundamental["sector"] or "").strip()
            if fundamental is not None
            else ""
        )
        metadata_sector=(
            str(meta["sector"] or "").strip()
            if meta is not None
            else ""
        )
        effective_sector=(
            fundamental_sector
            or metadata_sector
            or "Nieprzypisany"
        )

        p.update({
            "current_price":price,
            "fx":fx,
            "value_pln":value_pln,
            "unrealized_pln":value_pln-cost_pln if value_pln else 0.0,
            "return_pct":((native_value/native_cost)-1)*100 if native_value and native_cost else 0.0,
            "quote_time":q["quote_time"] if q else "",
            "sector":effective_sector,
            "liquidity_risk":meta["liquidity_risk"] if meta else "NORMALNE",
        })
        out.append(p)
    return out
