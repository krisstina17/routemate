"""
RouteMate - Naloga 8: povezava z dogodkovnim vodilom RabbitMQ (knjižnica pika)
Dve funkciji:
  objavi(sporocilo)   - pošlje sporočilo v vrsto "predlogi"      (kot sendToQueue v Node.js)
  poslusaj(obdelaj)   - čaka na sporočila iz vrste in jih obdela (kot consume v Node.js)
"""
import json

import pika

STREZNIK = "localhost"      # RabbitMQ teče lokalno (Docker), privzeta vrata 5672
VRSTA = "predlogi"          # ime vrste (queue) v RabbitMQ


def povezi():
    """Povezava (connection) in kanal (channel) do RabbitMQ; vrsto ustvari, če še ne obstaja."""
    povezava = pika.BlockingConnection(pika.ConnectionParameters(host=STREZNIK))
    kanal = povezava.channel()
    kanal.queue_declare(queue=VRSTA)              # kot assertQueue: ustvari vrsto, če je ni
    return povezava, kanal


def objavi(sporocilo):
    """Pošlje sporočilo (slovar) v vrsto. Ne čaka, da ga kdo obdela."""
    povezava, kanal = povezi()
    besedilo = json.dumps(sporocilo, ensure_ascii=False)       # slovar -> besedilo JSON
    kanal.basic_publish(exchange="",                           # privzeta (direct) izmenjava
                        routing_key=VRSTA,                     # sporočilo gre v vrsto "predlogi"
                        body=besedilo.encode("utf-8"))         # besedilo -> bajti
    povezava.close()


def poslusaj(obdelaj):
    """Čaka na sporočila iz vrste; za vsako pokliče funkcijo obdelaj(sporocilo).
    Ta funkcija se ne vrne - teče, dokler program teče."""
    povezava, kanal = povezi()

    def ob_sporocilu(kanal, metoda, lastnosti, telo):
        besedilo = telo.decode("utf-8")              # bajti -> besedilo
        sporocilo = json.loads(besedilo)             # besedilo JSON -> slovar
        obdelaj(sporocilo)

    # auto_ack=True: RabbitMQ sporočilo izbriše iz vrste takoj, ko ga dostavi poslušalcu
    kanal.basic_consume(queue=VRSTA, on_message_callback=ob_sporocilu, auto_ack=True)
    print(f"Poslušalec: čakam na sporočila v vrsti '{VRSTA}' ...")
    kanal.start_consuming()
