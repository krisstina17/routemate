# Naloga 7 – Poimenovane cevi (Named Pipes)

Spletna aplikacija RouteMate do tabele `vozila` v bazi ne dostopa neposredno. Do nje dostopa samo ločen proces – **strežnik baze** – s katerim aplikacija komunicira prek **poimenovane cevi** `\\.\pipe\RouteMateBaza`. Aplikacija pošlje zahtevek, strežnik ga izvede nad tabelo `vozila` in vrne odgovor, ki ga aplikacija prikaže.

## Poimenovane cevi

Navadna cev (`cat besedilo.txt | head -7`) poveže izhod enega procesa z vhodom drugega in obstaja le, dokler procesa tečeta. Poimenovana cev ima ime, v sistemu se pojavi kot datoteka (na Windows pod `\\.\pipe\`) in nanjo se lahko poveže kateri koli proces, ki pozna njeno ime.

V tej nalogi:

- cev **ustvari strežnik** (`Listener`) in obstaja, dokler strežnik teče,
- **odjemalec se poveže** nanjo (`Client`),
- povezava je **dvosmerna** – po isti povezavi gre zahtevek k strežniku in odgovor nazaj,
- za vsak zahtevek se vzpostavi nova povezava, ki se po odgovoru zapre; cev sama ostane odprta.

## Arhitektura

```text
Brskalnik ──HTTP──► app.py (Flask)
                       │  poslji(ukaz, podatki)          odjemalec.py
                       ▼
             poimenovana cev \\.\pipe\RouteMateBaza       (JSON zahtevek / JSON odgovor)
                       │
                       ▼
                streznik_baze.py ──SQL──► vozila.db (tabela vozila)
```

| Datoteka | Vloga |
|---|---|
| `streznik_baze.py` | ustvari cev, sprejema odjemalce enega za drugim, izvaja ukaze nad tabelo `vozila`, vrača odgovore |
| `odjemalec.py` | funkcija `poslji()` – pošlje ukaz, počaka na odgovor, ob nedosegljivem strežniku poskusi znova |
| `app.py`, `templates/index.html` | spletna stran, ki prikaže rezultate komunikacije |

Ob prvem zagonu strežnik ustvari bazo `vozila.db` s tabelo `vozila` in jo napolni z vozili iz Naloge 1 (`naloga1-xml-json/data/vozila.xml`).

## Protokol

Vsako sporočilo je JSON besedilo, pretvorjeno v bajte (UTF-8), ki se pošljejo po cevi.

Zahtevek:

```json
{"ukaz": "primerjaj_strosek",
 "podatki": {"uporabnik_id": 1, "km": 150, "cena_bencin": 1.45, "cena_dizel": 1.55}}
```

Odgovor:

```json
{"ok": true,
 "rezultat": [
   {"vozilo": "Toyota Yaris", "vrsta_goriva": "hibrid", "poraba": 4.2, "litri": 6.3, "strosek_eur": 9.13, "razlika_eur": 0.0},
   {"vozilo": "Renault Clio", "vrsta_goriva": "dizel", "poraba": 4.8, "litri": 7.2, "strosek_eur": 11.16, "razlika_eur": 2.03}
 ]}
```

Odgovor ob napaki:

```json
{"ok": false, "napaka": "Napačni podatki: Poraba mora biti med 1 in 30 l/100 km."}
```

### Ukazi

| Ukaz | Podatki | Rezultat |
|---|---|---|
| `seznam_vozil` | `uporabnik_id`, neobvezno `gorivo` | seznam vozil uporabnika |
| `dodaj_vozilo` | `uporabnik_id`, `znamka`, `model`, `vrsta_goriva`, `poraba` | `id` novega vozila |
| `uredi_vozilo` | `id` + enaki podatki kot pri dodajanju | `id` |
| `izbrisi_vozilo` | `id`, `uporabnik_id` | `izbrisano` |
| `primerjaj_strosek` | `uporabnik_id`, `km`, `cena_bencin`, `cena_dizel` | strošek poti za vsa vozila uporabnika, razvrščen od najcenejšega |

Strežnik podatke vozila preveri (obvezna znamka in model, znana vrsta goriva, poraba med 1 in 30 l/100 km). Neznan ukaz ali napačni podatki vrnejo `"ok": false` z opisom napake; strežnik deluje naprej.

## Potek komunikacije

**Strežnik**

1. `Listener(r"\\.\pipe\RouteMateBaza")` ustvari poimenovano cev.
2. `accept()` čaka, da se poveže odjemalec.
3. Strežnik največ 5 s čaka na zahtevek (`poll(5)`), ga prebere (`recv_bytes` → besedilo → slovar), izvede ukaz in pošlje odgovor (slovar → besedilo → `send_bytes`).
4. Povezavo zapre in čaka na naslednjega odjemalca. Odjemalci se obdelujejo eden za drugim.

**Odjemalec** (`poslji`)

1. `Client(r"\\.\pipe\RouteMateBaza")` se poveže na cev.
2. Pošlje zahtevek in največ 5 s čaka na odgovor.
3. Če cev ne obstaja (strežnik ni zagnan) ali je povezava prekinjena, poskusi znova – največ 3-krat s premorom 0,5 s.
4. Vedno vrne slovar s ključem `ok`; aplikaciji zato ni treba loviti izjem.

## Delovanje, ko strežnik ni na voljo

Aplikacija se ne sesuje. Stran se vedno naloži; zgoraj desno je prikazano stanje povezave (**Povezano** / **Ni povezave**). Ko strežnik ni dosegljiv, se namesto podatkov prikaže sporočilo *Storitev trenutno ni na voljo* z gumbom **Poskusi znova**. Ko strežnik zaženemo, klik na gumb ponovno naloži podatke.

## Zagon

Namestitev:

```bash
cd naloga7-cevi
pip install -r requirements.txt
```

Najprej zaženemo strežnik baze (terminal 1):

```bash
python streznik_baze.py
```

Nato spletno aplikacijo (terminal 2):

```bash
python app.py
```

Aplikacija je dostopna na http://127.0.0.1:5001.

Cev je med delovanjem strežnika vidna med poimenovanimi cevmi sistema (PowerShell):

```powershell
[System.IO.Directory]::GetFiles("\\.\pipe\") | Select-String RouteMate
```

## Tehnologije

Python, `multiprocessing.connection` (`Listener` in `Client` – na Windows delujeta s poimenovanimi cevmi), SQLite, Flask.
