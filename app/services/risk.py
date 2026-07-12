
from collections import defaultdict
from app.portfolio.positions import valued_positions

def analyze(conn):
    positions=[p for p in valued_positions(conn) if p["value_pln"]>0]
    total=sum(p["value_pln"] for p in positions)
    by_ticker=defaultdict(float); by_sector=defaultdict(float); by_market=defaultdict(float); by_currency=defaultdict(float)
    for p in positions:
        by_ticker[p["ticker"]]+=p["value_pln"]; by_sector[p["sector"]]+=p["value_pln"]
        by_market[p["market"]]+=p["value_pln"]; by_currency[p["currency"]]+=p["value_pln"]
    pct=lambda v:(v/total*100) if total else 0
    rank=sorted(by_ticker.items(),key=lambda x:x[1],reverse=True)
    top3=pct(sum(v for _,v in rank[:3])); top5=pct(sum(v for _,v in rank[:5]))
    settings={r["key"]:float(r["value"]) for r in conn.execute("SELECT key,value FROM risk_settings")}
    warnings=[]; penalty=0
    for ticker,value in rank:
        share=pct(value)
        if share>settings.get("max_position_pct",12):
            warnings.append(f"{ticker}: {share:.1f}% portfela")
            penalty += min(15,(share-12)*1.5)
    for sector,value in by_sector.items():
        share=pct(value)
        if share>settings.get("max_sector_pct",30):
            warnings.append(f"Sektor {sector}: {share:.1f}%")
            penalty += min(15,share-30)
    if top3>settings.get("top3_warning_pct",45):
        warnings.append(f"TOP 3: {top3:.1f}%")
        penalty+=10
    if top5>settings.get("top5_warning_pct",65):
        warnings.append(f"TOP 5: {top5:.1f}%")
        penalty+=8
    score=max(0,round(100-penalty))
    return {
        "score":score,"top3":top3,"top5":top5,"warnings":warnings,
        "by_ticker":sorted(by_ticker.items(),key=lambda x:x[1],reverse=True),
        "by_sector":sorted(by_sector.items(),key=lambda x:x[1],reverse=True),
        "by_market":sorted(by_market.items(),key=lambda x:x[1],reverse=True),
        "by_currency":sorted(by_currency.items(),key=lambda x:x[1],reverse=True),
        "positions":positions,"total":total
    }
