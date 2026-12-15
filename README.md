# SWG Infinity unter Fedora KDE Plasma

Dieses Repository richtet SWG Infinity auf Fedora 45 KDE Plasma mit Lutris ein.
Es verwendet den gepinnten, für SWG Infinity gepatchten `SWG-Proton-1-test1`-
Runner sowie eine feste WebView2-Runtime. Diese Kombination behebt den
bekannten weißen Launcher-Bildschirm.

## Ziel

Nach dem ersten Befehl ist der Launcher installiert und in Lutris registriert.
Die einzigen erwarteten manuellen Schritte sind gegebenenfalls der
`sudo`-Passwortdialog sowie ein möglicher WebView2-/Launcher-Dialog.

## Voraussetzungen

- Fedora 45 KDE Plasma, x86_64
- Internetzugang
- Administrationsrechte über Polkit (`pkexec`)
- Eine unterstützte GPU mit Vulkan-Treiber

## Installation

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
./bin/swg-infinity setup
```

Das Setup führt diese Schritte aus:

1. Installiert Lutris und benötigte Fedora-Pakete.
2. Lädt den gepatchten SWG-Proton-1-test1-Runner herunter und prüft die
   SHA-256-Summe.
3. Erstellt einen 64-Bit-Wine-Prefix unter `~/Games/swg-infinity`.
4. Lädt den aktuellen Infinity Launcher herunter.
5. Extrahiert die offiziellen Launcher-/Anti-Cheat-Dateien nach `C:\SWGInfinity`.
6. Lädt die feste WebView2-Runtime herunter und prüft ihre SHA-256-Summe.
7. Stellt die Runtime unter `~/.local/share/swg-infinity/webview2-fixed` bereit.
8. Registriert SWG Infinity in Lutris mit den getesteten Einstellungen.

Die Dateien liegen standardmäßig hier:

- Prefix: `~/Games/swg-infinity`
- SWG-Proton: `~/.local/share/lutris/runners/wine/SWG-Proton-1-test1`
- Feste WebView2-Runtime: `~/.local/share/swg-infinity/webview2-fixed`
- Downloads: `~/.cache/swg-infinity-linux`
- Status: `~/.local/state/swg-infinity-linux`

## Nutzung

```bash
./bin/swg-infinity start     # über Lutris starten
./bin/swg-infinity update    # Launcher aktualisieren
./bin/swg-infinity sync      # Spiel-Dateien zuverlässig herunterladen
./bin/swg-infinity doctor    # Installation prüfen
./bin/swg-infinity check     # nur Voraussetzungen prüfen
```

Alternativ stehen dieselben Befehle über `make` bereit:

```bash
make setup
make update
make start
make sync
make doctor
make test
```

## Maschinen-spezifische Einstellungen

Für einen anderen Installationspfad oder eine andere Lutris-Datenablage:

```bash
cp config/local.env.example config/local.env
$EDITOR config/local.env
```

`config/local.env` wird nicht in Git eingecheckt.

## Verwendete Workarounds

- `fsync: false`
- `PROTON_NO_FSYNC=1`
- `WINEFSYNC=0`
- `MouseWarpOverride: disable`
- Feste WebView2-Runtime über `WEBVIEW2_BROWSER_EXECUTABLE_FOLDER`
- WebView2 mit `--disable-gpu`, `--disable-gpu-compositing` und ohne Vulkan

Die GPU-Deaktivierung reduziert unter WebView2 bekannte Maus-/Rendering-Probleme.
Wenn die Maus weiterhin versetzt ist, prüfe zuerst die KDE-Skalierung und
verwende im Lutris-Spielprofil die Option `Mouse Warp Override = disable`.

## Fehleranalyse

```bash
./bin/swg-infinity doctor
lutris -d
```

Logs des Launchers und von Lutris liegen in den jeweiligen Programmdaten.
Der Setup-Status liegt unter `~/.local/state/swg-infinity-linux`.

Wenn der Launcher beim Start gelegentlich abstürzt, starte ihn über Lutris
einmalig erneut. Die Konfiguration entspricht der Community-Anleitung; ein
zweiter Start ist weiterhin der bekannte Workaround.

## Aktualisierung auf einem neuen Rechner

1. Repository klonen.
2. `./bin/swg-infinity setup` ausführen.
3. Bei Bedarf `config/local.env` anpassen.
4. `./bin/swg-infinity start` ausführen.

Der Setup-Prozess ist idempotent: Bereits installierte Komponenten werden
übersprungen, der Launcher wird nur bei geändertem Download neu installiert.
