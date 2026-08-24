from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import re, threading
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL="https://gragieldowa.pl/spolka_arkusz_zl/spolka/{ticker}/"
class OrderBookProviderError(RuntimeError): pass
class _P(HTMLParser):
    def __init__(self):
        super().__init__(); self.t=None; self.r=None; self.c=None; self.tables={"arkusz_left":[],"arkusz_right":[]}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="table" and a.get("id") in self.tables: self.t=a.get("id")
        elif self.t and tag=="tr": self.r=[]
        elif self.t and self.r is not None and tag in ("td","th"): self.c=[]
    def handle_data(self,d):
        if self.c is not None: self.c.append(d)
    def handle_endtag(self,tag):
        if self.t and self.r is not None and self.c is not None and tag in ("td","th"):
            self.r.append(" ".join(" ".join(self.c).split())); self.c=None
        elif self.t and self.r is not None and tag=="tr":
            if self.r: self.tables[self.t].append(self.r)
            self.r=None
        elif self.t and tag=="table": self.t=None

def _n(v):
    try:return float(str(v).replace(" ","").replace(",","."))
    except:return None
def _i(v):
    n=_n(v); return int(n) if n is not None else None
def _level(r): return {"price":_n(r[0]) if len(r)>0 else None,"volume":_i(r[1]) if len(r)>1 else None,"value":_n(r[2]) if len(r)>2 else None,"orders":_i(r[3]) if len(r)>3 else None}

def parse_order_book_html(html:str,*,requested_ticker:str)->dict:
    t=requested_ticker.strip().upper()
    if not re.fullmatch(r"[A-Z0-9_]{1,15}",t): raise OrderBookProviderError("Nieprawidłowy ticker.")
    e=re.search(r'<div[^>]*class=["\']error["\'][^>]*>(.*?)</div>',html,re.I|re.S)
    if e: raise OrderBookProviderError(" ".join(re.sub(r"<[^>]+>"," ",e.group(1)).split()) or "Instrument nie istnieje.")
    title=re.search(r"<title>(.*?)</title>",html,re.I|re.S); title_text=" ".join(re.sub(r"<[^>]+>"," ",title.group(1)).split()) if title else ""
    if t not in title_text.upper(): raise OrderBookProviderError("Odpowiedź źródła nie potwierdza tickera.")
    p=_P(); p.feed(html); br=p.tables["arkusz_left"]; ar=p.tables["arkusz_right"]; br=br[1:] if len(br)>1 else []; ar=ar[1:] if len(ar)>1 else []
    bids=[_level(x) for x in br[:5]]; asks=[_level(x) for x in ar[:5]]
    if not bids or not asks: raise OrderBookProviderError("Źródło nie zwróciło kompletnego arkusza.")
    m=re.search(r"Ostatnia aktualizacja:\s*([^<]+)",html,re.I); st=m.group(1).strip().rstrip('.') if m else None
    bb,ba=bids[0]["price"],asks[0]["price"]; spread=pct=None
    if bb is not None and ba is not None:
        spread=ba-bb; mid=(ba+bb)/2; pct=spread/mid*100 if mid else None
    h=sha256(repr((bids,asks)).encode()).hexdigest()[:16]
    return {"market":"GPW","ticker":t,"source":"GraGieldowa.pl / Notoria S.A.","source_timestamp":st,"delay_notice":"Dane opóźnione co najmniej 15 minut; timestamp strony nie potwierdza świeżości arkusza.","bids":bids,"asks":asks,"best_bid":bb,"best_ask":ba,"spread":spread,"spread_pct":pct,"book_hash":h}
_state={}; _lock=threading.Lock()
def fetch_order_book(ticker:str,timeout:float=12.0)->dict:
    t=ticker.strip().upper(); req=Request(BASE_URL.format(ticker=t.lower()),headers={"User-Agent":"Inwestor/5.0 OrderBookViewer","Accept":"text/html"})
    try:
        with urlopen(req,timeout=timeout) as r:
            html=r.read().decode(r.headers.get_content_charset() or "utf-8",errors="replace")
    except HTTPError as e: raise OrderBookProviderError(f"HTTP {e.code}") from e
    except (URLError,TimeoutError,OSError) as e: raise OrderBookProviderError(f"Nie udało się pobrać arkusza: {e}") from e
    s=parse_order_book_html(html,requested_ticker=t); now=datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with _lock:
        prev=_state.get(t); changed=prev is None or prev["hash"]!=s["book_hash"]; since=now if changed else prev["since"]; _state[t]={"hash":s["book_hash"],"since":since}
    return {**s,"fetched_at":now,"book_changed":changed,"unchanged_since":since}
