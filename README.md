# MyggeWetter für Home Assistant

Custom-Integration für [MyggeWetter](https://wetter.mygge.de) von Moonquito: Vorhersage des Deutschen
Wetterdienstes (MOSMIX) an der nächsten Station, Radar mit 2-Stunden-Nowcast, „Mygge meldet“ und
amtliche DWD-Warnungen. Kein Konto, kein API-Schlüssel.

*English: Home Assistant integration for MyggeWetter (DWD MOSMIX forecast, radar nowcast, DWD warnings
for Germany). No account or API key. Install via HACS custom repository or copy
`custom_components/myggewetter` into your config folder. Entity names come in English and German.*

## Was du bekommst

Je eingerichtetem Ort ein Gerät mit:

| Entität (Name) | Inhalt | Quelle (API) |
|---|---|---|
| Wetter (`weather.<ort>`) | Jetzt, 48 Stunden, rund 10 Tage | `/v1/forecast` |
| Niederschlag-Ausblick | Satz wie „Regen in etwa 25 Min.“ | `/v1/forecast` |
| Regen beginnt in / Regen endet in | Minuten laut Radar-Nowcast | `/v1/forecast` |
| Radar-Niederschlag | mm/h am Punkt (RV-Radar) | `/v1/forecast` |
| Regnet (Radar), Binärsensor | regnet es gerade laut Radar | `/v1/forecast` |
| Mygge meldet | Kopfzeile, Hinweise als Attribut `notices` | `/v1/notices` |
| Hinweise | Anzahl Hinweise | `/v1/notices` |
| DWD-Warnung, Binärsensor | amtliche DWD-Warnung aktiv, Details im Attribut `warnings` | `/v1/notices` |
| Streu-Wecker | `streuen` / `nicht_noetig` / `unklar` | `/v1/alltag` (ab API v15) |
| Scheibe kratzen | `eis` / `schnee` / `reif` / `trocken` / `frei` / `unklar` | `/v1/alltag` (ab API v15) |

Namen gibt es auf Deutsch und Englisch. Mit englischer Oberfläche heißen die Entitäten z. B.
`sensor.<ort>_gritting_alarm` oder `binary_sensor.<ort>_dwd_warning`.

„Mygge meldet“, Streu-Wecker und Scheibe kratzen sind Einschätzungen, **keine amtlichen Warnungen**.
Amtlich ist nur, was der DWD-Warnung-Sensor zeigt.

Solange der Server `/v1/alltag` noch nicht hat, sind die beiden Alltagshilfe-Sensoren „nicht verfügbar“;
die Integration fragt dann nur alle 6 Stunden erneut.

## Installation

Voraussetzung: Home Assistant 2025.6 oder neuer (getestet mit 2026.10).

**Manuell:** Ordner `custom_components/myggewetter` nach `<config>/custom_components/myggewetter`
kopieren, Home Assistant neu starten.

**HACS (benutzerdefiniertes Repository):** In HACS → Integrationen → ⋮ → Benutzerdefinierte Repositories
die Adresse dieses Repositorys mit Typ „Integration“ eintragen, „MyggeWetter“ installieren, neu starten.
Das geht nur, wenn das Repository öffentlich ist; dieses Verzeichnis ist dafür so aufgebaut, dass es
1:1 die Wurzel eines eigenen Repositorys sein kann (`custom_components/`, `hacs.json`, `README.md`).

Danach: Einstellungen → Geräte & Dienste → Integration hinzufügen → „MyggeWetter“. Ort per Name suchen
(GeoNames, Deutschland) oder auf der Karte wählen; Standard ist dein Zuhause. Jeden weiteren Ort
genauso hinzufügen. Unter „Konfigurieren“ stellst du Aufsteh- und Abfahrtszeit für die Alltagshilfe ein
(5-Minuten-Schritte, Standard 06:30 / 07:30).

## Abruf und Grenzen

Alle 10 Minuten je Ort: `/v1/forecast` (48 Stunden), `/v1/notices` und, falls vorhanden, `/v1/alltag`,
also höchstens 3 Anfragen pro Ort und 10 Minuten. Der Server erlaubt 120 Anfragen pro Minute und Adresse.
Bei 429 oder Serverfehler bleibt der letzte Stand stehen, Home Assistant versucht es beim nächsten Takt
wieder. Fällt nur `/v1/notices` aus, läuft das Wetter weiter.

Die Integration speichert nur die Koordinaten des Ortes (in der Konfiguration von Home Assistant) und
schickt sie, auf 4 Nachkommastellen gerundet, an die MyggeWetter-API.

## Datenquellen und Lizenzen

| Was | Quelle | Lizenz |
|---|---|---|
| Vorhersage, Stunden, Tage | DWD MOSMIX_S / MOSMIX_L | DWD Open Data, Namensnennung „Quelle: Deutscher Wetterdienst“ |
| Radar, Nowcast | DWD RV-Komposit | DWD Open Data |
| Gewitterzellen in „Mygge meldet“ | DWD KONRAD3D | DWD Open Data |
| Amtliche Warnungen | DWD Warnungen (WFS) | DWD Open Data |
| Ortssuche beim Einrichten | GeoNames | CC BY 4.0 |

Die genutzten Endpunkte verwenden **kein Open-Meteo**. Die Quellenangabe steht im Attribut
`attribution` der Entitäten.

## Entwicklung

```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest -q
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

`tests/test_contract.py` prüft die Test-Antworten gegen den API-Vertrag: im Monorepo gegen
`../api/openapi.json`, eigenständig gegen die Kopie `tests/fixtures/openapi.json`.
