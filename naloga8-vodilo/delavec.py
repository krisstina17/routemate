"""
RouteMate - Naloga 8: DELAVEC (poslušalec) - samostojen program
Čaka na sporočila v vrsti "predlogi", za vsako pokliče Gemini in rezultat zapiše v rezultati.db.
Z app.py nima neposredne povezave - sporočila dobi samo prek RabbitMQ.
Zagon: python delavec.py
"""
import time

from dotenv import load_dotenv
from pika.exceptions import AMQPError

load_dotenv()                     # prebere GEMINI_API_KEY iz datoteke .env

import llm
import rezultati
import vodilo


def obdelaj(sporocilo):
    """Pokliče se za vsako sporočilo iz vrste: vpraša Gemini in zapiše rezultat."""
    id_zahtevka = sporocilo["id"]
    print(f"Delavec: prejel zahtevek {id_zahtevka}, kličem Gemini ...")
    try:
        predlog = llm.predlagaj(sporocilo["vnos"])
        rezultati.zapisi(id_zahtevka, "koncano", predlog=predlog.model_dump())   # objekt -> slovar
        print(f"Delavec: zahtevek {id_zahtevka} končan")
    except Exception as e:
        rezultati.zapisi(id_zahtevka, "napaka", napaka=f"Napaka pri klicu modela: {e}")
        print(f"Delavec: zahtevek {id_zahtevka} ni uspel ({e})")


if __name__ == "__main__":
    # če RabbitMQ (še) ne teče, poskusimo znova čez 5 s
    while True:
        try:
            vodilo.poslusaj(obdelaj)
        except AMQPError:
            print("Delavec: RabbitMQ ni dosegljiv, nov poskus čez 5 s ...")
            time.sleep(5)
