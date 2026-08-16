
import math, json
from datetime import datetime
from collections import defaultdict
from app.portfolio.positions import valued_positions,fx_rates
from app.services.watchlist import signal

def build_plan(conn,cash,reserve_pct,max_position_pct,include_near=False):
    positions=valued_positions(conn)
    current_total=sum(p["value_pln"] for p in positions)
    investable=cash*(1-reserve_pct/100)
    projected_total=current_total+investable
    current=defaultdict(float)
    for p in positions: current[p["ticker"]]+=p["value_pln"]
    rates=fx_rates(conn)
    quotes={r["ticker"]:float(r["price"]) for r in conn.execute("SELECT ticker,price FROM quotes")}
    candidates=[]
    for row in conn.execute("SELECT * FROM watchlist WHERE enabled=1"):
        price=quotes.get(row["ticker"],0.0); fx=rates.get(row["currency"],0.0)
        sig=signal(price,row)
        allowed={"KUP 1","KUP 2","KUP 3"}
        if include_near: allowed.add("BLISKO ZAKUPU")
        if sig not in allowed or price<=0 or fx<=0: continue
        target=min(float(row["target_weight"] or 8),max_position_pct)
        target_value=projected_total*target/100
        gap=max(0,target_value-current.get(row["ticker"],0))
        if gap<=0: continue
        score={"KUP 3":100,"KUP 2":90,"KUP 1":80,"BLISKO ZAKUPU":60}[sig]
        candidates.append((score,row,price,fx,gap,target,sig))
    candidates.sort(key=lambda x:(x[0],x[4]),reverse=True)
    remaining=investable; purchases=[]
    for priority,item in enumerate(candidates,1):
        _,row,price,fx,gap,target,sig=item
        unit=price*fx
        shares=math.floor(min(gap,remaining)/unit)
        if shares<=0: continue
        amount=shares*unit; remaining-=amount
        purchases.append({
            "priority":priority,"ticker":row["ticker"],"name":row["name"],
            "signal":sig,"shares":shares,"amount_pln":amount,
            "price":price,"currency":row["currency"],"target":target
        })
        if remaining<=0: break
    return {
        "created_at":datetime.now().isoformat(timespec="seconds"),
        "cash":cash,"reserve_pct":reserve_pct,"investable":investable,
        "allocated":sum(x["amount_pln"] for x in purchases),
        "cash_left":cash-sum(x["amount_pln"] for x in purchases),
        "purchases":purchases
    }

def save_plan(conn,plan,max_position_pct,user_id=None):
    cursor = conn.execute("""
        INSERT INTO purchase_plans(created_at,available_cash,reserve_pct,max_position_pct,plan_json)
        VALUES(?,?,?,?,?)
    """,(plan["created_at"],plan["cash"],plan["reserve_pct"],max_position_pct,json.dumps(plan,ensure_ascii=False)))
    if user_id is not None:
        owner_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='purchase_plan_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            conn.execute(
                "INSERT OR REPLACE INTO purchase_plan_owners(purchase_plan_id,user_id) VALUES(?,?)",
                (int(cursor.lastrowid), int(user_id)),
            )
    conn.commit()
