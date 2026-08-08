from __future__ import annotations
from typing import Any, Iterable
from app.backend.composite_rating_ranking import rank_composite_rating_universe
from app.backend.composite_data_quality import composite_data_quality

PRIORITY_ORDER={"TOP_PICK":0,"WATCH":1,"WAIT":2,"AVOID":3}

def _num(v:Any,d:float=0.0)->float:
    try: return d if v is None else float(v)
    except (TypeError,ValueError): return d

def classify_composite_priority(row:dict[str,Any])->tuple[str,str]:
    score=_num(row.get("score")); coverage=_num(row.get("coverage_pct")); confidence=_num(row.get("confidence_pct"))
    health=row.get("financial_health_score"); quality=row.get("quality_score"); valuation=row.get("valuation_score")
    if coverage<50 or confidence<45: return "WAIT","Brak wystarczających danych do wiarygodnej decyzji — uzupełnij dane przed oceną spółki."
    if health is not None and _num(health)<35: return "AVOID","Kondycja finansowa jest zbyt słaba względem pozostałych filarów."
    if score>=70 and coverage>=75 and confidence>=65 and (quality is None or _num(quality)>=45):
        return "TOP_PICK","Wysoki Composite Rating przy dobrym pokryciu i pewności danych."
    if score>=55 and coverage>=75 and confidence>=55:
        return "WATCH","Kandydat do dalszej analizy; wynik jest dodatni, ale nie spełnia progów TOP PICK."
    if score>=45:
        return "WAIT","Profil jest neutralny lub niejednoznaczny; warto poczekać na mocniejszy sygnał."
    if valuation is not None and _num(valuation)>=70:
        return "WAIT","Wycena wygląda atrakcyjnie, ale pozostałe filary nie potwierdzają jeszcze okazji."
    return "AVOID","Łączny profil nie uzasadnia obecnie priorytetu inwestycyjnego."

def prioritize_composite_rating_universe(conn,targets:Iterable[Any],*,limit:int=100,min_coverage_pct:float=0.0)->dict[str,Any]:
    ranking=rank_composite_rating_universe(conn,targets,limit=max(1,min(int(limit or 100),500)),min_coverage_pct=min_coverage_pct)
    items=[]
    for row in ranking.get("items") or []:
        row.update(composite_data_quality(row))
        action,reason=classify_composite_priority(row)
        items.append({**row,"priority_action":action,"priority_reason":reason})
    items.sort(key=lambda r:(PRIORITY_ORDER.get(r["priority_action"],99),-_num(r.get("score"),-1),-_num(r.get("confidence_pct")),-_num(r.get("coverage_pct")),r.get("market") or "",r.get("ticker") or ""))
    bounded=max(1,min(int(limit or 100),500)); items=items[:bounded]
    counts={k:0 for k in PRIORITY_ORDER}
    for item in items: counts[item["priority_action"]]+=1
    return {"items":items,"count":len(items),"universe_count":int(ranking.get("universe_count") or 0),"error_count":int(ranking.get("error_count") or 0),"errors":ranking.get("errors") or [],"min_coverage_pct":float(min_coverage_pct),"limit":bounded,"counts":counts}
