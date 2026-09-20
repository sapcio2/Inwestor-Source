from __future__ import annotations
import hashlib,json,sqlite3
from datetime import datetime

def _norm(a):
 out=[]
 for x in a or []:
  if isinstance(x,dict) and x.get("code"):
   out.append({k:str(x.get(k) or "").strip().upper() if k in ("severity","scope") else str(x.get(k) or "").strip() for k in ("code","severity","scope","message")})
 return sorted(out,key=lambda x:(x["code"],x["severity"],x["scope"],x["message"]))
def _fp(o,a): return hashlib.sha256(json.dumps({"overall":o,"alerts":a},sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def reconcile_system_alert_history(c,*,user_id,assessment):
 o=str(assessment.get("overall") or "UNKNOWN").upper(); a=_norm(assessment.get("alerts")); f=_fp(o,a); now=datetime.now().replace(microsecond=0).isoformat()
 if o not in {"OK","WARNING","CRITICAL"}: raise ValueError(o)
 r=c.execute("SELECT overall,fingerprint,alerts_json FROM system_alert_state WHERE user_id=?",(int(user_id),)).fetchone()
 if r is None:
  c.execute("INSERT INTO system_alert_state VALUES(?,?,?,?,?,?)",(int(user_id),o,f,json.dumps(a,ensure_ascii=False),now,now)); c.commit(); return {"baseline":True,"changed":False,"event_id":None}
 if str(r[1])==f:
  c.execute("UPDATE system_alert_state SET observed_at=? WHERE user_id=?",(now,int(user_id))); c.commit(); return {"baseline":False,"changed":False,"event_id":None}
 key=hashlib.sha256(f"{user_id}|{r[1]}|{f}".encode()).hexdigest()
 cur=c.execute("INSERT OR IGNORE INTO system_alert_events(user_id,event_key,from_overall,to_overall,from_fingerprint,to_fingerprint,from_alerts_json,to_alerts_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",(int(user_id),key,str(r[0]),o,str(r[1]),f,str(r[2]),json.dumps(a,ensure_ascii=False),now))
 eid=int(cur.lastrowid) if cur.rowcount else None
 c.execute("UPDATE system_alert_state SET overall=?,fingerprint=?,alerts_json=?,observed_at=?,updated_at=? WHERE user_id=?",(o,f,json.dumps(a,ensure_ascii=False),now,now,int(user_id))); c.commit(); return {"baseline":False,"changed":True,"event_id":eid}
def list_system_alert_events_after_id(c,*,user_id,after_id=0,limit=100):
 rows=c.execute("SELECT id,event_key,from_overall,to_overall,from_alerts_json,to_alerts_json,created_at FROM system_alert_events WHERE user_id=? AND id>? ORDER BY id LIMIT ?",(int(user_id),max(0,int(after_id)),max(1,min(int(limit),500)))).fetchall(); out=[]
 for r in rows:
  def d(v):
   try: return json.loads(v or "[]")
   except Exception: return []
  out.append({"id":int(r[0]),"event_key":r[1],"from_overall":r[2],"to_overall":r[3],"from_alerts":d(r[4]),"to_alerts":d(r[5]),"created_at":r[6]})
 return out
