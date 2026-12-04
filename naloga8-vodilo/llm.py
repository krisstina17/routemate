"""
RouteMate - klic modela Gemini (iz Naloge 4)
Iz vnosa uporabnika sestavi prompt, model vrne JSON, ki ga pretvorimo v objekt PredlogIzleta.
Klic traja nekaj sekund - zato ga v Nalogi 8 izvede poslušalec v ozadju.
"""
import os
from datetime import date

from google import genai

from modeli import PredlogIzleta


def letni_cas(datum):
    """Iz datuma določi letni čas."""
    m = datum.month
    if m in (12, 1, 2):
        return "zima"
    if m in (3, 4, 5):
        return "pomlad"
    if m in (6, 7, 8):
        return "poletje"
    return "jesen"


def sestavi_prompt(vnos):
    """Prompt sestavimo dinamično iz podatkov, ki jih je vnesel uporabnik."""
    datum = date.fromisoformat(vnos["datum"])
    interesi = ", ".join(vnos["interesi"]) or "karkoli"
    return (
        f"Si turistični svetovalec za Slovenijo. "
        f"Uporabnik začne pot v kraju {vnos['zacetek']} in želi z avtom voziti "
        f"največ {vnos['max_km']} km v eno smer. "
        f"Potuje {datum.strftime('%d. %m. %Y')} (letni čas: {letni_cas(datum)}), "
        f"družba: {vnos['druzba']}, proračun: {vnos['proracun']}. "
        f"Zanimajo ga: {interesi}. "
        f"Predlagaj natanko 3 različne resnične kraje v Sloveniji, ki niso {vnos['zacetek']} "
        f"in so od začetka oddaljeni največ {vnos['max_km']} km. "
        f"Aktivnosti naj bodo primerne za ta letni čas. "
        f"Odgovori v slovenščini, samo v JSON obliki po podani shemi."
    )


def predlagaj(vnos):
    """Pošlje prompt modelu in vrne objekt PredlogIzleta."""
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    odgovor = client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
        contents=sestavi_prompt(vnos),
        config={
            "response_mime_type": "application/json",                  # model naj vrne JSON
            "response_json_schema": PredlogIzleta.model_json_schema(),  # po naši shemi
        },
    )
    return PredlogIzleta.model_validate_json(odgovor.text)              # JSON besedilo -> objekt
