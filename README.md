# SWG Infinity unter Fedora KDE Plasma

Dieses Repository richtet SWG Infinity auf Fedora 45 KDE Plasma mit Lutris ein.
Es verwendet den gepinnten, für SWG Infinity gepatchten `SWG-Proton-11.0-13-patched`-
Runner sowie eine feste WebView2-Runtime. Diese Kombination behebt den
bekannten weißen Launcher-Bildschirm.

## Ziel

Nach dem ersten Befehl ist der Launcher installiert, die Spiel-Dateien sind
vollständig synchronisiert und der Eintrag ist in Lutris registriert. Der
Download umfasst etwa 6.86 GB und kann je nach Verbindung mehrere Stunden
dauern.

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
2. Lädt den gepatchten SWG-Proton-11.0-13-patched-Runner herunter und prüft die
   SHA-256-Summe.
3. Erstellt einen 64-Bit-Wine-Prefix unter `~/Games/swg-infinity`.
4. Lädt den aktuellen Infinity Launcher herunter.
5. Extrahiert die offiziellen Launcher-/Anti-Cheat-Dateien nach `C:\SWGInfinity`.
6. Lädt die feste WebView2-Runtime herunter und prüft ihre SHA-256-Summe.
7. Stellt die Runtime unter `~/.local/share/swg-infinity/webview2-fixed` bereit.
8. Lädt alle 51 SWG-Live-Dateien über Linux `curl` herunter und prüft deren MD5.
9. Registriert SWG Infinity in Lutris mit den getesteten Einstellungen.

Die Dateien liegen standardmäßig hier:

- Prefix: `~/Games/swg-infinity`
- SWG-Proton: `~/.local/share/lutris/runners/wine/SWG-Proton-11.0-13-patched`
- Feste WebView2-Runtime: `~/.local/share/swg-infinity/webview2-fixed`
- Downloads: `~/.cache/swg-infinity-linux`
- Status: `~/.local/state/swg-infinity-linux`

## Nutzung

```bash
./bin/swg-infinity start     # über Lutris starten
./bin/swg-infinity update    # Runner, Launcher, WebView2 und Spiel-Dateien aktualisieren
./bin/swg-infinity sync      # Spiel-Dateien herunterladen oder prüfen
./bin/swg-infinity doctor    # Installation prüfen
./bin/swg-infinity check     # nur Voraussetzungen prüfen
```

### Steam-Integration

```bash
./bin/swg-infinity steam-add   # Steam vorher komplett beenden
```

Trägt SWG Infinity als Non-Steam-Spiel ein (`bin/swg-infinity start`). Proton
läuft weiterhin über Lutris, Steam startet nur das Skript. Eine Sicherung von
`shortcuts.vdf` wird angelegt. Ein erneuter Aufruf aktualisiert den Eintrag.
Das Repo darf danach nicht verschoben werden.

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
- Native Synchronisation der Spiel-Dateien über Linux `curl` statt des
  Launcher-internen Windows-/Reqwest-Downloads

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

## Netzwerk-Fix

Der Infinity Launcher verwendet für seine Download-Anfragen eine
Windows-/Reqwest-HTTPS-Schicht, die unter Proton direkt nicht zuverlässig
Verbindungen zum SWG-CDN aufbauen kann. `./bin/swg-infinity start` erzeugt
daher automatisch eine lokale, vertrauenswürdige HTTPS-Strecke:

- Eine lokale Zertifizierungsstelle wird im Wine-Prefix als vertrauenswürdig
  eingetragen.
- Der Launcher verwendet den lokalen Proxy über die Windows-Systemproxy-
  Einstellungen.
- Manifest und Spiel-Dateien werden über diesen Proxy zuverlässig bedient.
- Der Proxy läuft nur während des Launcher-Prozesses und wird danach beendet.

`setup` synchronisiert die Dateien zusätzlich über Linux `curl`, und `doctor`
prüft sie anschließend. Der native Sync bleibt als deterministischer
Fallback für unterbrochene oder manuelle Updates verfügbar.

Weitere Details stehen in [TROUBLESHOOTING.md](./TROUBLESHOOTING.md).

## Aktualisierung auf einem neuen Rechner

1. Repository klonen.
2. `./bin/swg-infinity setup` ausführen.
3. Bei Bedarf `config/local.env` anpassen.
4. `./bin/swg-infinity sync` ausführen, falls `setup` unterbrochen wurde.
5. `./bin/swg-infinity start` ausführen.

Der Setup-Prozess ist idempotent: Bereits installierte Komponenten werden
übersprungen, der Launcher wird nur bei geändertem Download neu installiert.

## Updateablauf

`./bin/swg-infinity update` führt diese Schritte aus:

1. Prüft und aktualisiert den gepatchten `SWG-Proton-11.0-13-patched`-Runner.
2. Lädt den aktuellen Infinity Launcher herunter; eine neue Datei ersetzt
   nur die vorhandene Launcher-Installation.
3. Prüft die feste WebView2-Runtime und aktualisiert sie bei einer
   Versionsänderung.
4. Lädt das aktuelle SWG-Manifest über Linux `curl` herunter.
5. Prüft alle Spiel-Dateien anhand von Größe und MD5 und lädt nur neue oder
   geänderte Dateien erneut herunter.
6. Aktualisiert die Lutris-Konfiguration und prüft die gesamte Installation.

Der Launcher kann Updates nun über den lokalen TLS-Proxy selbst herunterladen.
Für eine vollständige Aktualisierung aller Komponenten bleibt
`./bin/swg-infinity update` der vorgesehene Prozess.

Für reine Spiel-Updates genügt:

```bash
./bin/swg-infinity sync
```
