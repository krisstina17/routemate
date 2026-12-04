"""
RouteMate - Naloga 8: skupna shramba rezultatov (SQLite)
app.py in delavec.py sta ločena programa, zato si rezultatov ne moreta deliti v pomnilniku.
Oba pišeta in bereta isto datoteko rezultati.db.
"""
import json
import sqlite3
from pathlib import Path

BAZA = Path(__file__).parent / "rezultati.db"


def povezava():
    con = sqlite3.connect(BAZA)
    con.execute("""CREATE TABLE IF NOT EXISTS zahtevki (
                       id TEXT PRIMARY KEY,
                       stanje TEXT NOT NULL,       -- v_teku / koncano / napaka
                       predlog TEXT,               -- JSON z destinacijami (ko je koncano)
                       napaka TEXT)""")
    return con


def zapisi(id_zahtevka, stanje, predlog=None, napaka=None):
    """Zapiše (ali posodobi) stanje zahtevka."""
    besedilo = json.dumps(predlog, ensure_ascii=False) if predlog else None   # slovar -> besedilo JSON
    with povezava() as con:
        con.execute("INSERT OR REPLACE INTO zahtevki (id, stanje, predlog, napaka) VALUES (?, ?, ?, ?)",
                    (id_zahtevka, stanje, besedilo, napaka))


def preberi(id_zahtevka):
    """Vrne slovar s stanjem zahtevka (kot ga pričakuje JavaScript)."""
    with povezava() as con:
        vrstica = con.execute("SELECT stanje, predlog, napaka FROM zahtevki WHERE id = ?",
                              (id_zahtevka,)).fetchone()
    if vrstica is None:
        return {"stanje": "napaka", "napaka": "Neznan zahtevek."}
    stanje, predlog, napaka = vrstica
    odgovor = {"stanje": stanje}
    if predlog:
        odgovor["predlog"] = json.loads(predlog)                                # besedilo JSON -> slovar
    if napaka:
        odgovor["napaka"] = napaka
    return odgovor
