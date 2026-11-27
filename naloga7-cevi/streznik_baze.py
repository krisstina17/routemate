r"""
RouteMate - Naloga 7: STREŽNIK BAZE prek poimenovane cevi
Samo ta proces dostopa do tabele vozila v bazi. Spletna aplikacija mu pošilja zahtevke
prek poimenovane cevi \\.\pipe\RouteMateBaza in prikaže njegove odgovore.

Protokol: zahtevek in odgovor sta JSON besedili, poslani kot bajti.
  zahtevek: {"ukaz": "seznam_vozil", "podatki": {"uporabnik_id": 1, "gorivo": "dizel"}}
  odgovor:  {"ok": true, "rezultat": [...]}   ali   {"ok": false, "napaka": "..."}

Zagon: python streznik_baze.py
"""
import json
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime
from multiprocessing.connection import Listener
from pathlib import Path

# ime poimenovane cevi - na Windows so vse poimenovane cevi pod \\.\pipe\
NASLOV = r"\\.\pipe\RouteMateBaza"

MAPA = Path(__file__).parent
BAZA = MAPA / "vozila.db"                       # datoteka z bazo (v njej je tabela 'vozila')
VOZILA_XML = MAPA.parent / "naloga1-xml-json" / "data" / "vozila.xml"

VRSTE_GORIVA = ["bencin", "dizel", "hibrid"]


def izpis(besedilo):
    """Izpis v terminal s časom, npr. [09:41:05] Strežnik: ..."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {besedilo}")


# ---------- BAZA ----------

def povezava():
    con = sqlite3.connect(BAZA)
    con.row_factory = sqlite3.Row               # vrstice kot slovar: v["znamka"]
    return con


def pripravi_bazo():
    """Ustvari tabelo vozila; če je prazna, jo napolni z vozili iz Naloge 1 (vozila.xml)."""
    with povezava() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS vozila (
                           id INTEGER PRIMARY KEY AUTOINCREMENT,
                           uporabnik_id INTEGER NOT NULL,
                           znamka TEXT NOT NULL,
                           model TEXT NOT NULL,
                           vrsta_goriva TEXT NOT NULL,
                           poraba REAL NOT NULL)""")
        prazna = con.execute("SELECT COUNT(*) FROM vozila").fetchone()[0] == 0
        if prazna and VOZILA_XML.exists():
            for v in ET.parse(VOZILA_XML).getroot().findall("vozilo"):
                con.execute("INSERT INTO vozila (uporabnik_id, znamka, model, vrsta_goriva, poraba) "
                            "VALUES (1, ?, ?, ?, ?)",
                            (v.findtext("znamka"), v.findtext("model"),
                             v.findtext("vrstaGoriva"), float(v.findtext("poraba"))))
            izpis("Strežnik: baza napolnjena z vozili iz vozila.xml")


# ---------- UKAZI (vsak ukaz = ena funkcija) ----------

def preveri_vozilo(p):
    """Preveri podatke o vozilu; vrne besedilo napake ali None, če je vse v redu."""
    if not p.get("znamka") or not p.get("model"):
        return "Znamka in model sta obvezna."
    if p.get("vrsta_goriva") not in VRSTE_GORIVA:
        return "Neznana vrsta goriva."
    try:
        poraba = float(p.get("poraba"))
    except (TypeError, ValueError):
        return "Poraba mora biti število."
    if not 1 <= poraba <= 30:
        return "Poraba mora biti med 1 in 30 l/100 km."
    return None


def seznam_vozil(p):
    """Vozila uporabnika; neobvezno samo izbrane vrste goriva."""
    sql = "SELECT * FROM vozila WHERE uporabnik_id = ?"
    parametri = [p["uporabnik_id"]]
    if p.get("gorivo"):
        sql += " AND vrsta_goriva = ?"
        parametri.append(p["gorivo"])
    with povezava() as con:
        vrstice = con.execute(sql + " ORDER BY znamka, model", parametri).fetchall()
    return [dict(v) for v in vrstice]           # sqlite3.Row -> slovar (da ga lahko pretvorimo v JSON)


def dodaj_vozilo(p):
    napaka = preveri_vozilo(p)
    if napaka:
        raise ValueError(napaka)
    with povezava() as con:
        cur = con.execute("INSERT INTO vozila (uporabnik_id, znamka, model, vrsta_goriva, poraba) "
                          "VALUES (?, ?, ?, ?, ?)",
                          (p["uporabnik_id"], p["znamka"].strip(), p["model"].strip(),
                           p["vrsta_goriva"], float(p["poraba"])))
        return {"id": cur.lastrowid}            # id novega vozila


def uredi_vozilo(p):
    napaka = preveri_vozilo(p)
    if napaka:
        raise ValueError(napaka)
    with povezava() as con:
        cur = con.execute("UPDATE vozila SET znamka = ?, model = ?, vrsta_goriva = ?, poraba = ? "
                          "WHERE id = ? AND uporabnik_id = ?",
                          (p["znamka"].strip(), p["model"].strip(), p["vrsta_goriva"],
                           float(p["poraba"]), p["id"], p["uporabnik_id"]))
    if cur.rowcount == 0:                       # nobena vrstica ni bila spremenjena
        raise ValueError("Vozilo ne obstaja.")
    return {"id": p["id"]}


def izbrisi_vozilo(p):
    with povezava() as con:
        cur = con.execute("DELETE FROM vozila WHERE id = ? AND uporabnik_id = ?",
                          (p["id"], p["uporabnik_id"]))
    if cur.rowcount == 0:
        raise ValueError("Vozilo ne obstaja.")
    return {"izbrisano": p["id"]}


def primerjaj_strosek(p):
    """Za pot dolžine km izračuna strošek goriva za VSA vozila uporabnika
    in jih razvrsti od najcenejšega do najdražjega."""
    km = float(p["km"])
    if km <= 0:
        raise ValueError("Razdalja mora biti večja od 0.")
    # hibrid toči bencin, zato ima isto ceno
    cene = {"bencin": float(p["cena_bencin"]), "hibrid": float(p["cena_bencin"]),
            "dizel": float(p["cena_dizel"])}

    rezultat = []
    for v in seznam_vozil({"uporabnik_id": p["uporabnik_id"]}):
        litri = km * v["poraba"] / 100
        rezultat.append({
            "vozilo": f'{v["znamka"]} {v["model"]}',
            "vrsta_goriva": v["vrsta_goriva"],
            "poraba": v["poraba"],
            "litri": round(litri, 2),
            "strosek_eur": round(litri * cene[v["vrsta_goriva"]], 2),
        })

    rezultat.sort(key=lambda x: x["strosek_eur"])          # od najcenejšega naprej
    if rezultat:
        najcenejse = rezultat[0]["strosek_eur"]
        for r in rezultat:
            r["razlika_eur"] = round(r["strosek_eur"] - najcenejse, 2)   # koliko dražje od najcenejšega
    return rezultat


# ime ukaza (besedilo iz zahtevka) -> funkcija, ki ga izvede
UKAZI = {
    "seznam_vozil": seznam_vozil,
    "dodaj_vozilo": dodaj_vozilo,
    "uredi_vozilo": uredi_vozilo,
    "izbrisi_vozilo": izbrisi_vozilo,
    "primerjaj_strosek": primerjaj_strosek,
}


# ---------- KOMUNIKACIJA PREK CEVI ----------

def izvedi(zahtevek):
    """Zahtevek (slovar) -> odgovor (slovar). Napačen zahtevek ne podre strežnika."""
    funkcija = UKAZI.get(zahtevek.get("ukaz"))
    if funkcija is None:
        return {"ok": False, "napaka": f"Neznan ukaz: {zahtevek.get('ukaz')}"}
    try:
        return {"ok": True, "rezultat": funkcija(zahtevek.get("podatki") or {})}
    except (ValueError, KeyError) as e:
        return {"ok": False, "napaka": f"Napačni podatki: {e}"}


def obdelaj(conn):
    """En odjemalec: preberi zahtevek, izvedi ukaz, pošlji odgovor, zapri povezavo."""
    try:
        if not conn.poll(5):                                   # največ 5 s čakamo, da odjemalec kaj pošlje
            izpis("Strežnik: odjemalec ni poslal zahtevka")
            return

        bajti = conn.recv_bytes()                              # preberemo bajte iz cevi
        besedilo = bajti.decode("utf-8")                       # bajti -> besedilo (str)
        zahtevek = json.loads(besedilo)                        # besedilo JSON -> slovar (dict)
        izpis(f"Strežnik: prejel ukaz {zahtevek.get('ukaz')}")

        odgovor = izvedi(zahtevek)                             # izvedemo ukaz -> slovar z odgovorom

        besedilo = json.dumps(odgovor, ensure_ascii=False)     # slovar -> besedilo JSON (č, š, ž ostanejo berljivi)
        conn.send_bytes(besedilo.encode("utf-8"))              # besedilo -> bajti, pošljemo po cevi
        izpis(f"Strežnik: poslal odgovor ({'OK' if odgovor['ok'] else odgovor['napaka']})")

    except (EOFError, OSError, json.JSONDecodeError) as e:
        izpis(f"Strežnik: napaka pri komunikaciji ({e})")      # odjemalec se je prekinil ali poslal neveljaven JSON
    finally:
        conn.close()                                           # povezavo zapremo v vsakem primeru, tudi ob napaki


def zazeni():
    pripravi_bazo()

    # Listener USTVARI poimenovano cev z imenom NASLOV; obstaja, dokler strežnik teče
    with Listener(NASLOV) as poslusalec:
        izpis(f"Strežnik: poslušam na {NASLOV}")
        while True:
            conn = poslusalec.accept()           # čakamo, da se poveže odjemalec (tu program stoji)
            izpis("Strežnik: vzpostavljena povezava")
            obdelaj(conn)                        # odjemalce obdelujemo enega za drugim


if __name__ == "__main__":
    zazeni()
