"""
RouteMate - Naloga 7: spletna aplikacija (odjemalec poimenovane cevi)
Aplikacija sama NE dostopa do tabele vozila v bazi - vse podatke dobi od strežnika baze prek cevi.
Zagon: python app.py  ->  http://127.0.0.1:5001
"""
from flask import Flask, flash, redirect, render_template, request, url_for

from odjemalec import poslji

app = Flask(__name__)
# Flask potrebuje skrivni ključ za flash sporočila ("Vozilo dodano."),
# ker jih hrani v podpisanem piškotku. S cevjo nima povezave.
app.secret_key = "naloga7-razvojni-kljuc"

UPORABNIK_ID = 1                          # demo uporabnik (v RouteMate je to prijavljeni uporabnik)
VRSTE_GORIVA = ["bencin", "dizel", "hibrid"]


def vozilo_iz_obrazca():
    """Podatki o vozilu iz obrazca -> slovar za ukaz dodaj_vozilo / uredi_vozilo."""
    return {
        "uporabnik_id": UPORABNIK_ID,
        "znamka": request.form["znamka"],
        "model": request.form["model"],
        "vrsta_goriva": request.form["vrsta_goriva"],
        "poraba": request.form["poraba"].replace(",", "."),   # 6,5 -> 6.5
    }


def sporocilo(odgovor, uspeh):
    """Flash sporočilo glede na odgovor strežnika."""
    if odgovor["ok"]:
        flash(uspeh, "ok")
    else:
        flash(odgovor["napaka"], "napaka")


@app.route("/")
def index():
    gorivo = request.args.get("gorivo", "")
    uredi_id = request.args.get("uredi", type=int)

    # 1) seznam vozil prek cevi - hkrati preverimo, ali strežnik deluje
    odgovor = poslji("seznam_vozil", {"uporabnik_id": UPORABNIK_ID, "gorivo": gorivo})
    povezan = odgovor["ok"]
    vozila = odgovor["rezultat"] if povezan else []

    # 2) primerjava stroška - samo, če je uporabnik vnesel razdaljo
    primerjava = None
    if povezan and request.args.get("km"):
        o = poslji("primerjaj_strosek", {
            "uporabnik_id": UPORABNIK_ID,
            "km": request.args["km"].replace(",", "."),
            "cena_bencin": request.args["cena_bencin"].replace(",", "."),
            "cena_dizel": request.args["cena_dizel"].replace(",", "."),
        })
        if o["ok"]:
            primerjava = o["rezultat"]
        else:
            flash(o["napaka"], "napaka")

    # vozilo, ki ga urejamo (če je v naslovu ?uredi=id)
    urejano = next((v for v in vozila if v["id"] == uredi_id), None)

    return render_template("index.html", povezan=povezan, vozila=vozila, primerjava=primerjava,
                           gorivo=gorivo, vrste=VRSTE_GORIVA, urejano=urejano, vnos=request.args)


@app.route("/dodaj", methods=["POST"])
def dodaj():
    sporocilo(poslji("dodaj_vozilo", vozilo_iz_obrazca()), "Vozilo dodano.")
    return redirect(url_for("index"))


@app.route("/uredi/<int:vid>", methods=["POST"])
def uredi(vid):
    podatki = vozilo_iz_obrazca()
    podatki["id"] = vid
    sporocilo(poslji("uredi_vozilo", podatki), "Vozilo posodobljeno.")
    return redirect(url_for("index"))


@app.route("/izbrisi/<int:vid>", methods=["POST"])
def izbrisi(vid):
    sporocilo(poslji("izbrisi_vozilo", {"id": vid, "uporabnik_id": UPORABNIK_ID}), "Vozilo izbrisano.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
