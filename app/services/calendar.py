
from datetime import datetime,date
EVENT_TYPES=["DYWIDENDA — ODCIĘCIE","DYWIDENDA — PRAWO","DYWIDENDA — WYPŁATA","RAPORT KWARTALNY","RAPORT PÓŁROCZNY","RAPORT ROCZNY","WZA","SPLIT","INNE"]

def save_event(conn,data,event_id=None):
    datetime.strptime(data["event_date"],"%Y-%m-%d")
    now=datetime.now().isoformat(timespec="seconds")
    if event_id is None:
        conn.execute("""
            INSERT INTO calendar_events(
                ticker,company_name,event_type,event_date,payment_date,
                amount_per_share,currency,reminder_days,status,source,notes,created_at,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,(data["ticker"],data["company_name"],data["event_type"],data["event_date"],data.get("payment_date",""),
             data.get("amount_per_share"),data.get("currency",""),data.get("reminder_days",3),
             data.get("status","PLANOWANE"),data.get("source","RĘCZNIE"),data.get("notes",""),now,now))
    else:
        conn.execute("""
            UPDATE calendar_events SET ticker=?,company_name=?,event_type=?,event_date=?,payment_date=?,
            amount_per_share=?,currency=?,reminder_days=?,status=?,source=?,notes=?,updated_at=? WHERE id=?
        """,(data["ticker"],data["company_name"],data["event_type"],data["event_date"],data.get("payment_date",""),
             data.get("amount_per_share"),data.get("currency",""),data.get("reminder_days",3),
             data.get("status","PLANOWANE"),data.get("source","RĘCZNIE"),data.get("notes",""),now,event_id))
    conn.commit()

def alert(row):
    if row["status"] in {"ZREALIZOWANE","ANULOWANE"}: return row["status"]
    days=(datetime.strptime(row["event_date"],"%Y-%m-%d").date()-date.today()).days
    if days<0: return "PO TERMINIE"
    if days==0: return "DZISIAJ"
    if days<=int(row["reminder_days"]): return f"ZA {days} DNI"
    return ""
