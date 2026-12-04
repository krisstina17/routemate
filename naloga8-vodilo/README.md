# Naloga 8 – Dogodkovno vodilo (RabbitMQ)

Predlogi destinacij z modelom Gemini trajajo nekaj sekund. Spletna aplikacija zato na modelu ne čaka: ob kliku **Predlagaj destinacije** pošlje zahtevek v vrsto **RabbitMQ** in uporabniku takoj odgovori. Ločen program **delavec** zahtevek prevzame iz vrste, pokliče Gemini in rezultat zapiše v bazo. Brskalnik vsaki 2 sekundi preveri, ali je rezultat pripravljen, in ga prikaže **brez osveževanja strani**, skupaj z obvestilom *Predlogi so pripravljeni*.

## Dogodkovno vodilo in RabbitMQ

Dogodkovno vodilo je posrednik med komponentami: pošiljatelj objavi sporočilo in ne čaka, kdo in kdaj ga bo obdelal; prejemnik sporočilo prevzame, ko je na voljo. Komponenti sta šibko sklopljeni in delujeta asinhrono. Če prejemnik trenutno ne teče, sporočilo počaka v vrsti.

RabbitMQ je posrednik sporočil, ki podpira protokol AMQP. V tej nalogi se uporablja:

| Pojem | Uporaba |
|---|---|
| povezava (connection) | `pika.BlockingConnection` do RabbitMQ na `localhost` |
| kanal (channel) | `povezava.channel()` – prek njega objavljamo in prejemamo |
| izmenjava (exchange) | privzeta (direct) izmenjava `""` – sporočilo gre v vrsto z imenom, podanim v `routing_key` |
| vrsta (queue) | `predlogi` |

## Arhitektura

Trije ločeni procesi, ki se poznajo samo prek RabbitMQ in skupne baze rezultatov:

```text
Brskalnik ──POST /predlagaj──► app.py (pošiljatelj) ──objavi──► RabbitMQ, vrsta "predlogi"
                                   │                                  │
                                   │ zapiše "v_teku"                  ▼
                                   ▼                         delavec.py (poslušalec) ──► Gemini
                              rezultati.db ◄────────── zapiše rezultat ┘
                                   ▲
Brskalnik ──GET /rezultat/<id> (vsaki 2 s)── app.py
```

| Datoteka | Vloga |
|---|---|
| `app.py` | spletna aplikacija: sprejme zahtevek, ga objavi v vrsto, vrača stanje zahtevka |
| `delavec.py` | samostojen program: posluša vrsto, pokliče Gemini, zapiše rezultat |
| `vodilo.py` | povezava z RabbitMQ: `objavi()` pošlje sporočilo v vrsto, `poslusaj()` čaka na sporočila |
| `rezultati.py` | skupna shramba rezultatov (SQLite `rezultati.db`), ki jo uporabljata `app.py` in `delavec.py` |
| `llm.py`, `modeli.py` | klic modela Gemini in razreda za JSON odgovor (iz Naloge 4) |
| `templates/index.html` | stran z obrazcem; JavaScript pošlje zahtevek, preverja rezultat in prikaže predloge |

## Potek

1. Uporabnik izpolni obrazec in klikne **Predlagaj destinacije**. JavaScript pošlje obrazec s `fetch` (stran se ne osveži).
2. `app.py` ustvari id zahtevka, v `rezultati.db` zapiše stanje `v_teku` in objavi sporočilo v vrsto `predlogi`:
   ```json
   {"id": "3f9a1c2b", "vnos": {"zacetek": "Maribor", "max_km": "100", "datum": "2026-12-12",
    "druzba": "par", "proracun": "srednji", "interesi": ["narava"]}}
   ```
3. `app.py` takoj vrne `{"id": "3f9a1c2b", "stanje": "v_teku"}`. Na strani se pojavi blok *AI pripravlja predloge …* s štetjem sekund.
4. RabbitMQ sporočilo dostavi programu `delavec.py`, ki pokliče Gemini (nekaj sekund) in rezultat zapiše v `rezultati.db` pod id zahtevka.
5. Brskalnik vsaki 2 s pokliče `GET /rezultat/3f9a1c2b`; `app.py` stanje prebere iz `rezultati.db`. Ko je `koncano`, se izrišejo tri kartice s predlogi in zeleno obvestilo, ki po nekaj sekundah izgine.

Uporabnik lahko pošlje nov zahtevek, ne da bi čakal na prejšnjega; vsak se prikaže v svojem bloku, ko je pripravljen.

Delavec uporablja `auto_ack=True`: RabbitMQ sporočilo izbriše iz vrste takoj, ko ga dostavi.

## Napake in neodvisnost komponent

- **Delavec ne teče:** zahtevki ostanejo v vrsti RabbitMQ (v konzoli so vidni kot *Ready*), na strani piše *AI pripravlja predloge …*. Ko delavca zaženemo, jih takoj obdela in predlogi se prikažejo.
- **Spletna aplikacija se ustavi:** delavec obdeluje naprej, rezultati ostanejo v `rezultati.db`.
- **RabbitMQ ne teče:** zahtevka ni mogoče objaviti, prikaže se rdeče obvestilo *Storitev za predloge trenutno ni na voljo*. Delavec se vsakih 5 s poskuša ponovno povezati.
- **Gemini vrne napako:** stanje zahtevka je `napaka`, prikaže se rdeče obvestilo z opisom.

## Zagon

RabbitMQ v Dockerju (z upravljalsko konzolo), prvič:

```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3-management
```

Ob naslednjih zagonih: `docker start rabbitmq`.

Namestitev:

```bash
cd naloga8-vodilo
pip install -r requirements.txt
# v datoteko .env vpišemo GEMINI_API_KEY (glej .env.example)
```

Terminal 1 – delavec:

```bash
python delavec.py
```

Terminal 2 – spletna aplikacija:

```bash
python app.py
```

Aplikacija je dostopna na http://127.0.0.1:5002.

Upravljalska konzola RabbitMQ je na http://localhost:15672 (uporabnik `guest`, geslo `guest`). Na zavihku **Queues** je vidna vrsta `predlogi`, število sporočil, ki čakajo (*Ready*), in število poslušalcev (*Consumers*).

## Tehnologije

Python, Flask, RabbitMQ (Docker), pika, SQLite, Google Gemini.
