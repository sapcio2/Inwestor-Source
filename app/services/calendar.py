
from datetime import datetime,date
EVENT_TYPES=["DYWIDENDA — ODCIĘCIE","DYWIDENDA — PRAWO","DYWIDENDA — WYPŁATA","RAPORT KWARTALNY","RAPORT PÓŁROCZNY","RAPORT ROCZNY","WZA","SPLIT","INNE"]

def _legacy_admin_user_id(conn):
    try:
        row=conn.execute("SELECT id FROM auth_users WHERE role='ADMIN' ORDER BY enabled DESC,id ASC LIMIT 1").fetchone()
    except Exception:
        return None
    if row is None: return None
    return int(row["id"] if hasattr(row,"keys") else row[0])


def _event_owner(conn,event_id):
    try:
        row=conn.execute("SELECT user_id FROM calendar_event_owners WHERE calendar_event_id=?",(int(event_id),)).fetchone()
    except Exception:
        return None
    if row is None: return None
    return int(row["user_id"] if hasattr(row,"keys") else row[0])


def save_event(conn,data,event_id=None,user_id=None):
    datetime.strptime(data["event_date"],"%Y-%m-%d")
    now=datetime.now().isoformat(timespec="seconds")
    owner_user_id=int(user_id) if user_id is not None else _legacy_admin_user_id(conn)
    if event_id is None:
        cursor=conn.execute("""
            INSERT INTO calendar_events(
                ticker,company_name,event_type,event_date,payment_date,
                amount_per_share,currency,reminder_days,status,source,notes,created_at,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,(data["ticker"],data["company_name"],data["event_type"],data["event_date"],data.get("payment_date",""),
             data.get("amount_per_share"),data.get("currency",""),data.get("reminder_days",3),
             data.get("status","PLANOWANE"),data.get("source","RĘCZNIE"),data.get("notes",""),now,now))
        event_id=int(cursor.lastrowid)
    else:
        if user_id is not None and _event_owner(conn,event_id) != int(user_id):
            raise ValueError("Nie znaleziono wydarzenia bieżącego użytkownika.")
        conn.execute("""
            UPDATE calendar_events SET ticker=?,company_name=?,event_type=?,event_date=?,payment_date=?,
            amount_per_share=?,currency=?,reminder_days=?,status=?,source=?,notes=?,updated_at=? WHERE id=?
        """,(data["ticker"],data["company_name"],data["event_type"],data["event_date"],data.get("payment_date",""),
             data.get("amount_per_share"),data.get("currency",""),data.get("reminder_days",3),
             data.get("status","PLANOWANE"),data.get("source","RĘCZNIE"),data.get("notes",""),now,event_id))
    if owner_user_id is not None:
        try:
            conn.execute("INSERT OR REPLACE INTO calendar_event_owners(calendar_event_id,user_id) VALUES(?,?)",(int(event_id),int(owner_user_id)))
        except Exception:
            if user_id is not None: raise
    conn.commit()
    return int(event_id)

def alert(row):
    if row["status"] in {"ZREALIZOWANE","ANULOWANE"}: return row["status"]
    days=(datetime.strptime(row["event_date"],"%Y-%m-%d").date()-date.today()).days
    if days<0: return "PO TERMINIE"
    if days==0: return "DZISIAJ"
    if days<=int(row["reminder_days"]): return f"ZA {days} DNI"
    return ""
