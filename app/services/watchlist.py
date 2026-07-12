
def signal(price,row):
    if price<=0: return "BRAK KURSU"
    if row["stop_loss"] is not None and price<=float(row["stop_loss"]): return "STOP / WERYFIKUJ"
    if row["buy3"] is not None and price<=float(row["buy3"]): return "KUP 3"
    if row["buy2"] is not None and price<=float(row["buy2"]): return "KUP 2"
    if row["buy1"] is not None and price<=float(row["buy1"]): return "KUP 1"
    if row["buy1"] is not None and price<=float(row["buy1"])*1.03: return "BLISKO ZAKUPU"
    if row["take_profit"] is not None and price>=float(row["take_profit"]): return "REDUKUJ"
    return "CZEKAJ"
