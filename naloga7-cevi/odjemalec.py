"""
RouteMate - Naloga 7: ODJEMALEC poimenovane cevi
Funkcija poslji() pošlje ukaz strežniku baze in vrne njegov odgovor.
Če strežnik (še) ni na voljo, poskusi večkrat, nato vrne napako - aplikacija se ne sesuje.
"""
import json
import time
from multiprocessing.connection import Client

from streznik_baze import NASLOV            # isto ime cevi kot na strežniku

POSKUSI = 3              # kolikokrat poskusimo vzpostaviti povezavo
PAVZA = 0.5              # sekunde med poskusi
CAKANJE_ODGOVORA = 5     # največ toliko sekund čakamo na odgovor


def poslji(ukaz, podatki=None):
    """Pošlje ukaz po cevi; vedno vrne slovar s ključem 'ok'."""
    zahtevek = {"ukaz": ukaz, "podatki": podatki or {}}
    besedilo = json.dumps(zahtevek, ensure_ascii=False)          # slovar -> besedilo JSON
    bajti = besedilo.encode("utf-8")                             # besedilo -> bajti (po cevi gredo bajti)

    for poskus in range(1, POSKUSI + 1):
        try:
            # Client se POVEŽE na obstoječo cev; po koncu bloka with se povezava zapre
            with Client(NASLOV) as conn:
                conn.send_bytes(bajti)                           # pošljemo zahtevek

                if not conn.poll(CAKANJE_ODGOVORA):              # strežnik ne odgovori pravočasno
                    return {"ok": False, "napaka": "Strežnik ni odgovoril pravočasno."}

                odgovor = conn.recv_bytes().decode("utf-8")      # bajti -> besedilo
                return json.loads(odgovor)                       # besedilo JSON -> slovar

        except (OSError, EOFError) as e:
            # cev ne obstaja (strežnik ni zagnan) ali je bila povezava prekinjena
            print(f"Odjemalec: poskus {poskus}/{POSKUSI} ni uspel ({e.__class__.__name__})")
            if poskus < POSKUSI:
                time.sleep(PAVZA)

    return {"ok": False, "napaka": "Strežnik baze ni dosegljiv."}
