"""
RouteMate - Naloga 8: spletna aplikacija (POŠILJATELJ)
Klik "Predlagaj" pošlje zahtevek v vrsto RabbitMQ in takoj vrne odgovor.
Zahtevek obdela ločen program delavec.py, ki rezultat zapiše v rezultati.db.
Brskalnik vsaki 2 s preveri, ali je rezultat pripravljen, in ga prikaže brez osveževanja strani.
Zagon: python app.py  ->  http://127.0.0.1:5002   (prej mora teči RabbitMQ, za obdelavo pa delavec.py)
"""
import uuid
from datetime import date

from flask import Flask, jsonify, render_template, request
from pika.exceptions import AMQPError

import rezultati
import vodilo

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", danes=date.today().isoformat())


@app.route("/predlagaj", methods=["POST"])
def predlagaj():
    """Iz obrazca naredi zahtevek, ga objavi v vrsto in TAKOJ vrne id (ne čaka na Gemini)."""
    vnos = {
        "zacetek": request.form["zacetek"],
        "max_km": request.form["max_km"],
        "datum": request.form["datum"],
        "druzba": request.form["druzba"],
        "proracun": request.form["proracun"],
        "interesi": request.form.getlist("interesi"),
    }
    id_zahtevka = uuid.uuid4().hex[:8]                # kratek naključni id, npr. "3f9a1c2b"
    rezultati.zapisi(id_zahtevka, "v_teku")

    try:
        vodilo.objavi({"id": id_zahtevka, "vnos": vnos})
    except AMQPError:                                 # RabbitMQ ne teče
        rezultati.zapisi(id_zahtevka, "napaka", napaka="Storitev za predloge trenutno ni na voljo.")

    return jsonify({"id": id_zahtevka, **rezultati.preberi(id_zahtevka)})


@app.route("/rezultat/<id_zahtevka>")
def rezultat(id_zahtevka):
    """Brskalnik vsaki 2 s vpraša, ali je zahtevek že obdelan."""
    return jsonify(rezultati.preberi(id_zahtevka))


if __name__ == "__main__":
    app.run(debug=True, port=5002)
