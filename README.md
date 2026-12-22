<p align="center">
  <img src="https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/mygge.png" width="96" alt="Mygge, die Mücke von Moonquito">
</p>

<h1 align="center">MyggeWetter für Home Assistant</h1>

<p align="center">
  Ehrliches Wetter vom Deutschen Wetterdienst für dein Zuhause: Vorhersage, Regenradar, amtliche Warnungen und Mygges Alltagstipps.<br>
  Kein Konto, kein API-Schlüssel, keine Werbung.
</p>

<p align="center">
  <a href="https://github.com/conuti-das/myggewetter-homeassistant/releases"><img src="https://img.shields.io/github/v/release/conuti-das/myggewetter-homeassistant?label=Version" alt="Version"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Benutzerdefiniert-41BDF5" alt="HACS"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2025.6%2B-41BDF5" alt="Home Assistant 2025.6+">
  <img src="https://img.shields.io/badge/Daten-DWD%20Open%20Data-0b5394" alt="DWD Open Data">
</p>

![Dashboard mit MyggeWetter: Vorhersage, Regen und Mygge, Alltagshilfe](https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/dashboard.png)

*Echte Daten für Köln vom 22.12.2026 am Morgen, Home Assistant im dunklen Design. Das Dashboard ist ein Beispiel aus Standard-Karten (Wettervorhersage und Kacheln), siehe [Beispiel-Dashboard](#beispiel-dashboard). Alle Entitäten folgen dem Design deines Home Assistant, hell wie dunkel:*

<details>
<summary>Dasselbe Dashboard im hellen Design</summary>

![Dashboard mit MyggeWetter im hellen Design](https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/dashboard-hell.png)

</details>

*English: Home Assistant integration for [MyggeWetter](https://wetter.mygge.de) (DWD MOSMIX forecast, radar nowcast,
official DWD warnings and everyday hints for places in Germany). No account or API key. Install via HACS custom
repository or copy `custom_components/myggewetter` into your config folder. Entity names come in English and German.*

## Was du bekommst

Je Ort ein Gerät mit einer Wetter-Entität und zehn Sensoren:

![Gerät „Köln“ mit allen Sensoren](https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/geraet.png)

| Entität | Zeigt | Quelle (API) |
|---|---|---|
| **Wetter** (`weather.<ort>`) | Jetzt, 48 Stunden, rund 10 Tage | `/v1/forecast` |
| **Niederschlag-Ausblick** | Satz wie „Trocken bis morgen 8 Uhr, dann Regen“ | `/v1/forecast` |
| **Regen beginnt in / Regen endet in** | Minuten laut Radar-Nowcast („unbekannt“, wenn kein Regen in Sicht ist) | `/v1/forecast` |
| **Radar-Niederschlag** | mm/h am Punkt (RV-Radar) | `/v1/forecast` |
| **Regnet (Radar)**, Binärsensor | regnet es gerade laut Radar | `/v1/forecast` |
| **Mygge meldet** | Kopfzeile, Hinweise im Attribut `notices` | `/v1/notices` |
| **Hinweise** | Anzahl Hinweise | `/v1/notices` |
| **DWD-Warnung**, Binärsensor | amtliche DWD-Warnung aktiv, Details im Attribut `warnings` | `/v1/notices` |
| **Streu-Wecker** | `streuen` / `nicht_noetig` / `unklar` | `/v1/alltag` |
| **Scheibe kratzen** | `eis` / `schnee` / `reif` / `trocken` / `frei` / `unklar` | `/v1/alltag` |

Namen gibt es auf Deutsch und Englisch, mit englischer Oberfläche heißen die Entitäten z. B.
`sensor.<ort>_gritting_alarm` oder `binary_sensor.<ort>_dwd_warning`. Icons wechseln mit dem Zustand
(Streu-Wecker, Scheibe, Regen, Warnung).

> **Wichtig:** „Mygge meldet“, Streu-Wecker und Scheibe kratzen sind Einschätzungen, **keine amtlichen Warnungen**.
> Amtlich ist nur, was der Sensor „DWD-Warnung“ zeigt.

## Dieselben Daten in der Web-App

Die Integration nutzt dieselbe API wie die Web-App [wetter.mygge.de](https://wetter.mygge.de). Die Bilder unten zeigen die **Web-App** in der sachlichen Ansicht, nicht Home Assistant: links dunkel, rechts hell. Aufgenommen am 22.12.2026 für Köln, mit echten Daten.

<p align="center">
  <img src="https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/webapp-sachlich-dunkel.png" width="280" alt="Web-App MyggeWetter, sachliche Ansicht, dunkel">
  &nbsp;
  <img src="https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/webapp-sachlich-hell.png" width="280" alt="Web-App MyggeWetter, sachliche Ansicht, hell">
</p>

## Installation

Voraussetzung: Home Assistant 2025.6 oder neuer (getestet mit 2026.10 und 2026.12). Das eigene Mygge-Logo in der
Integrationsliste zeigt Home Assistant ab 2026.3.

### Über HACS (empfohlen)

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=conuti-das&repository=myggewetter-homeassistant&category=integration)

Oder von Hand:

1. HACS → oben rechts ⋮ → **Benutzerdefinierte Repositories**
2. `https://github.com/conuti-das/myggewetter-homeassistant` eintragen, Typ **Integration**, hinzufügen
3. „MyggeWetter“ suchen, **Herunterladen**, Home Assistant neu starten

### Manuell

Ordner `custom_components/myggewetter` aus dem [neuesten Release](https://github.com/conuti-das/myggewetter-homeassistant/releases)
nach `<config>/custom_components/myggewetter` kopieren und Home Assistant neu starten.

## Einrichten

[![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=myggewetter)

**Einstellungen → Geräte & Dienste → Integration hinzufügen → „MyggeWetter“.** Ort per Name suchen
(GeoNames, Deutschland) oder leer lassen und den Punkt auf der Karte wählen; Standard ist dein Zuhause.

<p align="center"><img src="https://raw.githubusercontent.com/conuti-das/myggewetter-homeassistant/main/docs/images/ort-auswaehlen.png" width="560" alt="Ort auswählen beim Einrichten"></p>

Jeden weiteren Ort genauso hinzufügen. Unter **Konfigurieren** stellst du Aufsteh- und Abfahrtszeit für
die Alltagshilfe ein (5-Minuten-Schritte, Standard 06:30 / 07:30).

## Entfernen

1. **Einstellungen → Geräte & Dienste → MyggeWetter** öffnen, beim Ort auf ⋮ und **Löschen**. Das für jeden Ort wiederholen.
2. In HACS „MyggeWetter“ öffnen, ⋮ → **Entfernen**. Bei manueller Installation stattdessen den Ordner
   `<config>/custom_components/myggewetter` löschen.
3. Home Assistant neu starten.

Karten und Automationen, die MyggeWetter-Entitäten nutzen, löschst du selbst. Ein Konto gibt es nicht, online
musst du also nichts abmelden.

## Beispiel-Dashboard

Das Dashboard im Bild oben, zum Einfügen im Dashboard-Editor (⋮ → Raw-Konfigurationseditor).
`koln` durch deinen Ort ersetzen:

```yaml
views:
  - title: Wetter
    type: sections
    sections:
      - type: grid
        cards:
          - type: heading
            heading: Köln
          - type: weather-forecast
            entity: weather.koln
            forecast_type: daily
            grid_options: {columns: full}
          - type: weather-forecast
            entity: weather.koln
            forecast_type: hourly
            show_current: false
            grid_options: {columns: full}
      - type: grid
        cards:
          - type: heading
            heading: Regen und Mygge
          - type: tile
            entity: sensor.koln_mygge_meldet
            name: Mygge meldet
            grid_options: {columns: full}
          - {type: tile, entity: binary_sensor.koln_regnet_radar, name: Regnet gerade}
          - {type: tile, entity: sensor.koln_radar_niederschlag, name: Radar}
          - {type: tile, entity: sensor.koln_regen_beginnt_in, name: Regen beginnt in}
          - {type: tile, entity: binary_sensor.koln_dwd_warnung, name: DWD-Warnung}
      - type: grid
        cards:
          - type: heading
            heading: Alltagshilfe
          - {type: tile, entity: sensor.koln_streu_wecker, name: Streu-Wecker, grid_options: {columns: full}}
          - {type: tile, entity: sensor.koln_scheibe_kratzen, name: Scheibe kratzen, grid_options: {columns: full}}
          - {type: tile, entity: sensor.koln_niederschlag_ausblick, name: Niederschlag-Ausblick, grid_options: {columns: full}}
```

## Beispiel-Automationen

**Streu-Wecker aufs Handy**, wenn morgens gestreut werden sollte:

```yaml
automation:
  - alias: "Mygge: Streuen!"
    triggers:
      - trigger: state
        entity_id: sensor.koln_streu_wecker
        to: streuen
    actions:
      - action: notify.mobile_app_mein_telefon
        data:
          title: "Streu-Wecker"
          message: "{{ state_attr('sensor.koln_streu_wecker', 'text') or 'Glätte möglich, vor dem Losgehen streuen.' }}"
```

**Markise einfahren**, sobald das Radar Regen sieht:

```yaml
automation:
  - alias: "Regen: Markise rein"
    triggers:
      - trigger: state
        entity_id: binary_sensor.koln_regnet_radar
        to: "on"
    actions:
      - action: cover.close_cover
        target:
          entity_id: cover.markise
```

## Abruf, Datenschutz und Grenzen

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

`tests/test_contract.py` prüft die Test-Antworten gegen die Kopie des API-Vertrags in
`tests/fixtures/openapi.json`. Bei einer API-Änderung die Kopie erneuern.

## Lizenz

Code dieser Integration: MIT, siehe [LICENSE](LICENSE). Für die Wetterdaten gelten die oben genannten Quellenlizenzen.
