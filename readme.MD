# PyWord – Duits / Nederlands oefenprogramma

Een oefenprogramma om Duits te oefenen op A2-niveau, met drie oefentypen.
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

**Vereisten:** Python 3.10+ · [Gradio](https://gradio.app/) (alleen voor `--web`)

```bash
pip install gradio
```

## Oefentypen

| # | Type | Beschrijving |
|---|------|--------------|
| 1 | **Woordvertaling** | Duits ↔ Nederlands (instelbare richting), categorie-filter |
| 2 | **Zinvertaling** | Fuzzy beoordeling: kleine fouten & afwijkende woordvolgorde tellen als "bijna goed" of "gedeeltelijk" |
| 3 | **Invuloefening** | Vul het ontbrekende woord/de woorden in (focus op grammatica) |

## Modi

- **Normaal** — Directe feedback na elke vraag. Foute antwoorden komen opnieuw in de wachtrij totdat ze correct zijn.
- **Examen** — Geen feedback tijdens de toets. Na afloop een volledig overzicht met scores en details.

## Instellingen (CLI: menu `s` · Web: per tab)

- Richting woordvertaling: DE→NL, NL→DE, of willekeurig
- Richting zinvertaling: DE→NL, NL→DE, of willekeurig
- Aantal vragen per sessie
- Hints aan/uit (invuloefening)
- Examenmode aan/uit
- **Datasetkeuze** — kies per oefentype een specifieke lijst of "📚 Alles"

## Gegevensbestanden

Oefenmateriaal staat in JSON-bestanden met titel, verdeeld over submappen:

```
data/
├── words/            ← woordenlijsten
│   └── a2_basis.json
├── sentences/        ← zinnenlijsten
│   └── a2_basis.json
└── fill_in_blank/    ← invuloefeningen
    └── a2_basis.json
```

Voeg extra bestanden toe in dezelfde map — ze worden automatisch ontdekt.
Wanneer er meerdere bestanden in een map staan, verschijnt de optie "📚 Alles" om alles samen te oefenen.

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
{ "german": "Ich wohne in Berlin.", "dutch": "Ik woon in Berlijn.", "notes": "wohnen = wonen", "category": "wonen" }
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
├── test_smoke.py            ← geautomatiseerde smoketests (106 checks)
├── data/
│   ├── words/
│   │   └── a2_basis.json    ← woordenlijst (85 items)
│   ├── sentences/
│   │   └── a2_basis.json    ← zinnenlijst (32 items)
│   └── fill_in_blank/
│       └── a2_basis.json    ← invuloefeningen (30 items)
├── tests/
│   ├── word_test.py
│   ├── sentence_test.py
│   └── fill_in_blank_test.py
└── utils/
    ├── fuzzy.py             ← fuzzy matching + gedeelde helpers
    ├── display.py           ← terminal weergave (ANSI)
    └── data_loader.py       ← dataset-ontdekking & laden
```
