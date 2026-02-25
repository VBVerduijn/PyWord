# PyWord – Duits / Nederlands oefenprogramma

Een oefenprogramma om Duits te oefenen van A2- naar B1-niveau, met drie oefentypen en een uitgebreid thematisch curriculum (14 lijsten, 1 016 oefeningen).
Beschikbaar als **CLI** (terminal) én als **web-app** (Gradio).

## Snel starten

```bash
# Terminal-modus (standaard)
python3 main.py

# Web-interface (Gradio)
python3 main.py --web

# Web-interface met publieke link (ngrok-stijl)
python3 main.py --web --share
```

**Vereisten:** Python 3.10+ · [Gradio ≥ 6.0](https://gradio.app/) (alleen voor `--web`)

```bash
pip install "gradio>=6.0"
```

## Oefentypen

| # | Type | Beschrijving |
|---|------|--------------|
| 1 | **Woordvertaling** | Duits ↔ Nederlands (instelbare richting), categorie-filter |
| 2 | **Zinvertaling** | Fuzzy beoordeling: kleine fouten & afwijkende woordvolgorde tellen als "bijna goed" of "gedeeltelijk" |
| 3 | **Invuloefening** | Vul het ontbrekende woord/de woorden in (focus op grammatica) |

## Modi

- **Normaal** — Directe feedback na elke vraag. Foute antwoorden komen opnieuw in de wachtrij totdat ze correct zijn.
- **Examen** — Geen feedback tijdens de toets. Na afloop een volledig overzicht met scores en details. Vroegtijdig stoppen toont de tot dan toe behaalde resultaten.

## Web-interface

- **⏹ Stop-knop** tijdens elke oefening om vroegtijdig te stoppen (in examenmode worden de resultaten getoond)
- Tot **500 vragen** per sessie instelbaar via de slider
- Per tab: datasetkeuze, richting, examenmode, hints (invuloefening)

## Instellingen (CLI: menu `s` · Web: per tab)

- Richting woordvertaling: DE→NL, NL→DE, of willekeurig
- Richting zinvertaling: DE→NL, NL→DE, of willekeurig
- Aantal vragen per sessie (max 500)
- Hints aan/uit (invuloefening)
- Examenmode aan/uit
- **Datasetkeuze** — kies per oefentype een specifieke lijst of "📚 Alles"

## Gegevensbestanden

Oefenmateriaal staat in JSON-bestanden met titel, verdeeld over submappen:

```
data/
├── words/            ← 14 woordenlijsten (555 items)
├── sentences/        ← 14 zinnenlijsten  (236 items)
└── fill_in_blank/    ← 14 invuloefeningen (225 items)
```

Voeg extra bestanden toe in dezelfde map — ze worden automatisch ontdekt.
Wanneer er meerdere bestanden in een map staan, verschijnt de optie "📚 Alles" om alles samen te oefenen.

### Curriculum

Het curriculum loopt in vier fasen van A2 naar B1:

| Fase | Periode | Thema's |
|------|---------|---------|
| 1 | Basis | Dagelijks leven, Freiburg & stadsoriëntatie, Gezondheid |
| 2 | A2→B1 | Wonen, Reizen in B-W, Communicatie |
| 3 | B1 | Uni-leven, Arbeit & sollicitatie, Chemie & laboratorium, Behörden |
| 4 | B1+ | Meinungen, Nachrichten, Kultur Baden-Württemberg |

### Bestandsformaat

Elk JSON-bestand heeft een `title` en een `items`-array:

```json
{
  "title": "A2 – Basiswoordenschat",
  "items": [ ... ]
}
```

### Woordenformaat (`data/words/*.json`)
```json
{ "german": "das Haus", "dutch": "het huis", "category": "wonen" }
```

### Zinnenformaat (`data/sentences/*.json`)
```json
{ "german": "Ich wohne in Berlin.", "dutch": "Ik woon in Berlijn.", "notes": "wohnen = wonen" }
```

### Invulformaat (`data/fill_in_blank/*.json`)
```json
{ "sentence": "Ich ___ in Berlin.", "answer": "wohne", "hint": "wonen (ik-vorm)", "dutch_translation": "Ik woon in Berlijn." }
```

## Projectstructuur

```
PyWord/
├── main.py                  ← CLI-startpunt + --web flag
├── web_app.py               ← Gradio web-interface
├── test_smoke.py            ← geautomatiseerde smoketests (223 checks)
├── data/
│   ├── words/               ← 14 woordenlijsten (555 items)
│   ├── sentences/           ← 14 zinnenlijsten  (236 items)
│   └── fill_in_blank/       ← 14 invuloefeningen (225 items)
├── tests/
│   ├── word_test.py
│   ├── sentence_test.py
│   └── fill_in_blank_test.py
└── utils/
    ├── fuzzy.py             ← fuzzy matching + gedeelde helpers
    ├── display.py           ← terminal weergave (ANSI)
    └── data_loader.py       ← dataset-ontdekking & laden
```
