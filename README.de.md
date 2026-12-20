[English](README.md) | **Deutsch**

# SWG Infinity unter Fedora (GNOME)

Dieses Repository richtet SWG Infinity auf Fedora 45 (GNOME) mit Lutris ein.
Der Infinity Launcher ist ein Windows-Programm und läuft hier unter Wine/Proton.
Drei Bausteine machen das zuverlässig möglich:

1. **Gepatchter Runner:** der gepinnte `SWG-Proton-11.0-13-patched` (dwproton
   11.0-13 mit einem Wine-ole32-Patch). Der Patch verhindert einen Absturz des
   Launchers beim Schließen des Fensters (`RevokeDragDrop`).
2. **Feste WebView2-Runtime:** Microsofts Fixed Version Runtime statt der
   Evergreen-Installation. Das behebt den bekannten weißen Launcher-Bildschirm.
3. **Lokaler TLS-Proxy:** damit kann der Launcher unter Proton selbst
   Manifest, Updates und Spiel-Dateien laden (siehe [Netzwerk-Fix](#netzwerk-fix)).
   Ohne ihn scheitern die Downloads im Launcher mit `CDN_UNAVAILABLE`.

## Ziel

Nach dem ersten Befehl sind Runner, Wine-Prefix, Launcher und WebView2
eingerichtet und das Spiel ist in Lutris registriert. Danach startest du das
Spiel im Repository mit `./bin/swg-infinity start`. Das Setup ist auf möglichst
wenig manuelle Schritte ausgelegt und soll auf weiteren Rechnern identisch laufen.

![Infinity Launcher unter Fedora 45 auf einem Surface Pro 9](./docs/launcher.png)

*Der Infinity Launcher läuft unter Fedora 45 Workstation mit GNOME/Wayland (Surface Pro 9, Display 2880×1920 @ 2x).*

## Voraussetzungen

- Fedora 45 Workstation (GNOME), x86_64 (KDE Plasma ist noch nicht getestet)
- Internetzugang
- Administrationsrechte über Polkit (`pkexec`)
- Eine unterstützte GPU mit Vulkan-Treiber
- Lutris (das Setup installiert UMU bei Bedarf automatisch)

## Installation

### Schnellinstallation – ein Befehl

> **Im Terminal ausführen:**
>
> ```bash
> curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
> ```
>
> Klont das Repository nach `~/swg-infinity-linux` und startet das Setup. Zum
> Installieren der Pakete erscheint eine Passwortabfrage. Danach starten mit
> `cd ~/swg-infinity-linux && ./bin/swg-infinity start`.

Einen anderen Zielordner wählst du mit `SWG_INSTALL_DIR=/pfad`. Wer das Skript vor
dem Ausführen lesen möchte, findet es in [install.sh](install.sh).

### UMU

`setup` installiert UMU automatisch, wenn kein funktionierendes `umu-run`
gefunden wird: Es lädt das offizielle UMU-1.4.4-Zipapp-Release, prüft dessen
SHA-256-Summe und installiert es nach
`~/.local/share/lutris/runtime/umu/umu-run`. Beim ersten Einsatz (während des
Setups) lädt UMU die Steam-Runtime (rund 700 MB) nach `~/.local/share/umu`.

Fedora 45 hat kein `umu-launcher`-Paket, und die RPMs aus dem UMU-Release
lassen sich dort nicht installieren (sie erwarten eine ältere Python-ABI).
Für eine manuelle Installation (Offline-Rechner oder eigenes `SWG_UMU_RUN`)
vor dem Installieren beide SHA-256-Summen prüfen:

```bash
curl -fLO https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar
# Archiv-SHA256, erwartet: eb590691841f7fad3fc3ad8fd5db4ccb87849fe7948e62b28ece7a4ee48cc851
sha256sum umu-launcher-1.4.4-zipapp.tar
tar -xf umu-launcher-1.4.4-zipapp.tar
# Launcher-SHA256, erwartet: d0005a58602041229cc467dab03dc0c0b9e8cce09a8145b16b7683244cf17804
sha256sum umu/umu-run
install -Dm755 umu/umu-run ~/.local/bin/umu-run
```

Eine manuelle Installation unter `~/.local/bin` wird automatisch gefunden.

### Von Hand

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
./bin/swg-infinity setup
```

Das Setup führt diese Schritte aus:

1. Installiert Lutris und benötigte Fedora-Pakete, einschließlich 32-Bit-
   Bibliotheken für Grafik, Vulkan, GnuTLS und glibc.
2. Lädt den gepatchten SWG-Proton-11.0-13-patched-Runner herunter und prüft die
   SHA-256-Summe.
3. Installiert UMU aus dem offiziellen Release, falls kein funktionierendes UMU
   vorhanden ist, und prüft die SHA-256-Summe.
4. Erstellt einen 64-Bit-Wine-Prefix unter `~/Games/swg-infinity` über UMU/Proton.
5. Lädt den aktuellen Infinity Launcher herunter.
6. Extrahiert die offiziellen Launcher-/Anti-Cheat-Dateien nach `C:\SWGInfinity`.
7. Lädt die feste WebView2-Runtime herunter und prüft ihre SHA-256-Summe.
8. Stellt die Runtime unter `~/.local/share/swg-infinity/webview2-fixed` bereit.
9. Lädt die SWG-Live-Dateien vorab über Linux `curl` und prüft sie per MD5
   (optional, siehe [Netzwerk-Fix](#netzwerk-fix); der Launcher kann das
   über den Proxy auch selbst).
10. Registriert SWG Infinity in Lutris mit den getesteten Einstellungen.

Die Dateien liegen standardmäßig hier:

- Prefix: `~/Games/swg-infinity`
- SWG-Proton: `~/.local/share/lutris/runners/wine/SWG-Proton-11.0-13-patched`
- Feste WebView2-Runtime: `~/.local/share/swg-infinity/webview2-fixed`
- Downloads: `~/.cache/swg-infinity-linux`
- Status: `~/.local/state/swg-infinity-linux`

## Nutzung

Die folgenden relativen Befehle setzen `cd ~/swg-infinity-linux` (oder dein
gewähltes Installationsverzeichnis) voraus.

```bash
./bin/swg-infinity start     # Proxy starten und Launcher über Lutris öffnen
./bin/swg-infinity update    # Runner, Launcher, WebView2 und Spiel-Dateien aktualisieren
./bin/swg-infinity sync      # Spiel-Dateien per curl prüfen/nachladen (Fallback)
./bin/swg-infinity self-update  # dieses Tool per git pull aktualisieren
./bin/swg-infinity doctor    # Installation prüfen
./bin/swg-infinity check     # nur Voraussetzungen prüfen
```

### Steam-Integration

```bash
./bin/swg-infinity steam-add   # fragt, ob Steam beendet und neu gestartet werden darf
```

Trägt SWG Infinity als Non-Steam-Spiel ein (`bin/swg-infinity start`). Proton
läuft weiterhin über Lutris, Steam startet nur das Skript. Eine Sicherung von
`shortcuts.vdf` wird angelegt. Ein erneuter Aufruf aktualisiert den Eintrag.
Das Repo darf danach nicht verschoben werden.

`steam-add` setzt außerdem Icon und Bilder:

- **Icon:** Profilbild von `github.com/swginfinity`, wird beim Eintragen geladen
  und unter `SWG_STATE_DIR` abgelegt. Die Quelle lässt sich mit
  `SWG_STEAM_ICON_URL` ändern.
- **Cover, Kachel, Banner:** entstehen aus [docs/steam-artwork.png](docs/steam-artwork.png)
  (nur das Motiv, ohne Launcher-Menü) und landen in `userdata/<id>/config/grid/`.
  Dafür wird `python3-pillow` benötigt (kommt mit `setup`).

Steam muss dafür beendet sein; läuft es, fragt `steam-add`, ob es Steam beenden
darf (`steam -shutdown`), und startet es danach wieder. Eine Beschreibung kann Steam bei Nicht-Steam-Spielen
nicht anzeigen. Die Bilder stammen aus dem Launcher bzw. von SWG Infinity und
gehören den jeweiligen Rechteinhabern.

Getestet: Der Start über die Steam-Verknüpfung funktioniert unter Fedora 45
Workstation (GNOME/Wayland).

### Update-Abfrage beim Start

![Update-Dialog beim Start über Steam](docs/update-dialog.png)

*Beispiel: Update-Dialog beim Start über Steam (GNOME/Wayland).*

`start` prüft kurz (max. 8 Sekunden), ob das Repository neuere Änderungen hat,
und fragt dann nach, ob aktualisiert werden soll. Das funktioniert auch als
Steam-Verknüpfung: Ohne Terminal erscheint ein Dialog (`zenity` unter GNOME). Ohne Netz, mit lokalen Änderungen am Repo oder ohne
Dialogmöglichkeit wird die Abfrage übersprungen und normal gestartet. Abschalten in
`config/local.env` mit `SWG_AUTO_UPDATE_CHECK=false`. Nach einem Update ggf.
`./bin/swg-infinity update` ausführen, wenn Runner- oder Launcher-Versionen
geändert wurden.

### Deinstallation

```bash
./bin/swg-infinity uninstall                # fragt vorher nach
./bin/swg-infinity uninstall --yes          # ohne Rückfrage
./bin/swg-infinity uninstall --keep-prefix  # Prefix inkl. Spiel-Dateien behalten
./bin/swg-infinity uninstall --keep-cache   # Download-Cache behalten
```

Entfernt den Lutris-Eintrag, die Steam-Verknüpfung (Steam wird beendet und neu gestartet),
Runner, WebView2-Runtime, Status inkl. lokaler TLS-Zertifikate, den Wine-Prefix
mit den Spiel-Dateien und den Download-Cache. Das Repository, `config/local.env`
und installierte Fedora-Pakete bleiben erhalten. Auch UMU und die Steam-Runtime
bleiben erhalten (siehe [Bekannte Einschränkungen](#bekannte-einschränkungen)).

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

### Darstellungsgröße des Launchers

Der Launcher ist eine WebView2-(Chromium-)Anwendung. Strg + Mausrad ändert
den Zoom nur für die laufende Sitzung. Dauerhaft stellst du die Größe über den
Wine-DPI-Wert ein, dem der Launcher folgt. Die Skalierung ist standardmäßig
**nicht** gesetzt (Standard = 1.0) und lässt sich jederzeit ändern:

```bash
./bin/swg-infinity scale          # aktuellen Wert anzeigen
./bin/swg-infinity scale 1.5      # z. B. 1.25, 1.5 oder 2.0 für HiDPI-Displays
./bin/swg-infinity scale reset    # zurück auf Standard (1.0)
```

> **Hinweis:** Der Wert gilt für den gesamten Wine-Prefix. Er vergrößert daher
> **Launcher und Spiel** gemeinsam, auch die Fenstergrößen. Eine Skalierung
> nur für den Launcher ist nicht vorgesehen. Wer das Spiel klein halten will,
> setzt den Wert zurück (`scale reset`) und passt Auflösung und Oberfläche in
> den Spieloptionen an.

**Warum und woran getestet:** Auf einem Surface Pro 9 mit einem 13"-Display bei
2880×1920 (Desktop-Skalierung 2x) war der Launcher bei 100 % kaum lesbar. Die
Einführung der Skalierung und alle Tests dazu liefen auf dieser Auflösung:
2.0 war gut lesbar, machte das Fenster aber sehr groß, 1.8 war der beste
Kompromiss. Auf Displays mit normaler Auflösung (z. B. 1920×1080) brauchst du
sie in der Regel nicht.

Ist das Spiel zu klein oder zu groß, zusätzlich im Launcher unter **Settings → Quality
of Life → Display & Scaling** die Optionen **Fullscreen downscale (4K monitor /
TV)** und **Fullscreen downscale factor** anpassen (siehe [TROUBLESHOOTING.de.md](TROUBLESHOOTING.de.md)).

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

Der Befehl speichert den Wert als `SWG_LAUNCHER_SCALE` in `config/local.env`
(das lässt sich auch von Hand bearbeiten). `start` zeigt den aktiven Wert beim
Starten an.

`start` schreibt den Wert beim Start in den Wine-Prefix
(`LogPixels` = 96 × Skalierung). Ohne den Eintrag bleibt die Einstellung
unverändert; zum Zurücksetzen `SWG_LAUNCHER_SCALE=1.0` setzen und einmal
starten. Die Chromium-Option `--force-device-scale-factor` wirkt hier nicht,
weil der Launcher die WebView2-Argumente selbst setzt.

## Verwendete Workarounds

- `fsync: false`
- `PROTON_NO_FSYNC=1`
- `WINEFSYNC=0`
- `MouseWarpOverride: disable`
- Feste WebView2-Runtime über `WEBVIEW2_BROWSER_EXECUTABLE_FOLDER`
- Neue Wine-Prefixe werden über UMU/Proton (`umu-run`) initialisiert; fehlt
  UMU, bricht das Setup mit einem Fehler ab. Bestehende Prefixe bleiben unverändert
- Launcher-Oberfläche (WebView2) mit `--disable-gpu`, `--disable-gpu-compositing`
  und deaktiviertem Vulkan nur für den eingebetteten Browser des Launchers; das
  Spiel selbst nutzt weiterhin Vulkan über DXVK
- Lokaler TLS-Proxy mit eigener CA für die Launcher-Downloads (siehe
  [Netzwerk-Fix](#netzwerk-fix))
- Optional: native Dateisynchronisation über Linux `curl` als Fallback

Die GPU-Deaktivierung reduziert unter WebView2 bekannte Maus-/Rendering-Probleme.
Wenn die Maus weiterhin versetzt ist, prüfe zuerst die Skalierung des Desktops (GNOME) und
verwende im Lutris-Spielprofil die Option `Mouse Warp Override = disable`.

## Fehleranalyse

```bash
./bin/swg-infinity doctor
lutris -d
```

Logs des Launchers und von Lutris liegen in den jeweiligen Programmdaten.
Der Setup-Status liegt unter `~/.local/state/swg-infinity-linux`.

## Netzwerk-Fix

**Problem:** Der Infinity Launcher lädt über eine Windows-/reqwest-HTTPS-Schicht.
Unter Proton baut sie keine Verbindung zum SWG-CDN auf. Der Launcher meldet
Download-Fehler (`CDN_UNAVAILABLE`), obwohl die Server erreichbar sind und
`curl` unter Linux problemlos funktioniert.

**Lösung:** `./bin/swg-infinity start` startet einen lokalen Proxy
([scripts/tls-proxy.py](./scripts/tls-proxy.py)) und leitet den Launcher darüber:

1. Eine lokale Zertifizierungsstelle (CA) wird erzeugt und im Wine-Prefix als
   vertrauenswürdig eingetragen
   ([scripts/prepare-tls-proxy.py](./scripts/prepare-tls-proxy.py)). Der
   private Schlüssel bleibt lokal in `~/.local/state/swg-infinity-linux/tls`.
2. Die Windows-Systemproxy-Einstellungen im Prefix zeigen auf
   `127.0.0.1:18080`.
3. Der Proxy fängt nur die Hosts `updater.swginfinity.com`,
   `api2.swginfinity.com` und `repo.steampowered.com` ab. Alles andere wird
   unverändert weitergeleitet.
4. Manifest und Spiel-Dateien lädt der Proxy mit Linux `curl` (mit Resume und
   MD5-Prüfung) und reicht sie an den Launcher weiter. Der Launcher sieht
   einen normalen, funktionierenden Download.
5. Der Proxy läuft nur, solange der Launcher läuft, und wird danach beendet.

Dadurch funktionieren auch Updates direkt im Launcher. `sync` und `update`
bleiben als Fallback, z. B. für unterbrochene Downloads oder zum Vorabladen.

**Sicherheit:** Die CA gilt nur in diesem Wine-Prefix und auf diesem Rechner,
nicht im Linux-System oder Browser.

Weitere Details stehen in [TROUBLESHOOTING.de.md](./TROUBLESHOOTING.de.md).

## Einrichtung auf einem neuen Rechner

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

Der Launcher kann Updates über den lokalen TLS-Proxy selbst herunterladen.
Für eine vollständige Aktualisierung aller Komponenten bleibt
`./bin/swg-infinity update` der vorgesehene Prozess. Reine Spiel-Updates
lassen sich bei Problemen mit `./bin/swg-infinity sync` nachholen.

## Bekannte Einschränkungen

- `update` installiert oder aktualisiert UMU nicht. Fehlt UMU (zum Beispiel
  vor dem Anlegen eines neuen Prefixes), einmal `setup` ausführen.
- `uninstall` behält die UMU-Installation im Lutris-Runtime-Verzeichnis, da
  Lutris sie mit anderen Spielen teilen kann. Auch die Steam-Runtime unter
  `~/.local/share/umu` (rund 700 MB mit dem gepinnten Runner, mehr wenn weitere
  Proton-Versionen genutzt werden) und der UMU-Cache unter `~/.cache/umu`
  bleiben erhalten. Diese Verzeichnisse selbst löschen, sobald kein anderes
  Spiel sie mehr braucht.
- Downloads sind nicht gesperrt. `setup`, `update` und `start` nicht parallel
  ausführen.

## Danksagung

Lizenztexte und Hinweise zu Drittsoftware: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

- **[Einharr](https://github.com/Einharr)** – für den gepatchten Proton-Runner
  (ein [dwproton](https://github.com/dawn-winery/dwproton-mirror)-Build mit dem
  Wine-ole32-Patch) und für das verkleinerte Paket der WebView2-Runtime aus
  [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (MIT-Lizenz). Beide werden hier als Release-Dateien weiterverteilt; der
  Runner ist Einharrs Build `SWG-Proton-1-test1`, umbenannt in
  `SWG-Proton-11.0-13-patched`.
- **Microsoft** – die WebView2-Runtime selbst (Fixed Version Runtime, Microsoft
  Edge WebView2) ist Microsoft-Software (Copyright Microsoft Corporation); der
  Lizenzhinweis liegt als [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt) bei.
  Siehe auch
  [developer.microsoft.com/microsoft-edge/webview2](https://developer.microsoft.com/en-us/microsoft-edge/webview2).
- **SWG Infinity** –
  [swginfinity.com](https://swginfinity.com)
- **SWGEmu** – für das Emulator-Projekt und seine Community:
  [swgemu.com](https://www.swgemu.com)
- **Grumic** – für die Community-Anleitung im SWG-Infinity-Discord
  mit der Ausgangskonfiguration
  (GE-Proton, deaktiviertes Fsync, WebView2).
- Valve (Proton), GloriousEggroll, Lutris und das Wine-Projekt.

## Entstehung

Dieses Projekt wurde mit Hilfe von GitHub Copilot erstellt. Es ist ein inoffizielles
Community-Projekt und steht in keiner Verbindung zu SWG Infinity.
