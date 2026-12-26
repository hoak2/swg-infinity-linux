[English](README.md) | **Deutsch**

[![CI](https://github.com/hoak2/swg-infinity-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/hoak2/swg-infinity-linux/actions/workflows/ci.yml) [![Neuestes Release](https://img.shields.io/github/v/release/hoak2/swg-infinity-linux)](https://github.com/hoak2/swg-infinity-linux/releases/latest) [![Lizenz: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

# SWG Infinity Launcher unter Linux

Den **SWG Infinity**-Launcher unter Linux mit Lutris, Proton und einer
gepinnten WebView2 Fixed Version Runtime installieren und nutzen, um auf
[SWG Infinity](https://www.swginfinity.com/) zu spielen – dem größten und
aktivsten Pre-Combat-Upgrade-(Pre-CU-)Star-Wars-Galaxies-Emulator-Server auf
der Open-Source-Plattform SWGEmu. Ein Befehl installiert alles, was der
Windows-Launcher benötigt, und trägt das Spiel in Lutris ein.

![SWG Infinity unter Linux](docs/designer.webp)

## Inhalt

- [Funktionen](#funktionen)
- [Unterstützte Systeme und Voraussetzungen](#unterstützte-systeme-und-voraussetzungen)
- [Installation](#installation)
- [Bedienung](#bedienung)
- [Launcher-Skalierung](#launcher-skalierung)
- [Updates und Deinstallation](#updates-und-deinstallation)
- [Fehlerbehebung](#fehlerbehebung)
- [Bekannte Einschränkungen](#bekannte-einschränkungen)
- [Sicherheit und Datenschutz](#sicherheit-und-datenschutz)
- [Sicherheit](#sicherheit)
- [Support und Feedback](#support-und-feedback)
- [Mitwirken](#mitwirken)
- [Entwicklung und Tests](#entwicklung-und-tests)
- [Lizenz und Drittanbieter-Komponenten](#lizenz-und-drittanbieter-komponenten)

## Funktionen

- Einrichtung mit einem Befehl: Das Setup installiert Lutris, Runner, UMU,
  WebView2 und die Spiel-Dateien und trägt das Spiel in Lutris ein.
- Vermeidet das weiße Launcher-Fenster durch das Anlegen des Wine-Prefixes
  über UMU/Proton; ein direkt mit Wine angelegter Prefix kann das Fenster weiß
  lassen. Das Setup installiert außerdem eine gepinnte WebView2-Runtime.
- Leitet Manifest-, Update- und Spiel-Datei-Anfragen des Launchers über einen
  lokalen Proxy.
- Optionale Steam-Verknüpfung, einstellbare Launcher-Skalierung und eine
  Installationsprüfung (`doctor`).
- Trägt SWG Infinity mit einem Desktop-Eintrag in das Anwendungsmenü ein und
  kann mit `hide-clutter` die eingebauten Wine-Hilfseinträge ausblenden.
- Wieder entfernbar: `uninstall` entfernt Prefix, Runner, WebView2-Runtime,
  Proxy-Zertifikate und den Download-Cache.

## Unterstützte Systeme und Voraussetzungen

Erfolgreich getestet auf x86_64 in allen großen Linux-Distributionsfamilien:

- **Debian/Ubuntu (`apt`)**: Ubuntu 26.04 LTS, Pop!_OS
- **Fedora/RHEL (`dnf`/`rpm-ostree`)**: Fedora 45 (GNOME und KDE Plasma), Nobara, Bazzite
- **Arch (`pacman`)**: Arch Linux, CachyOS, Manjaro
- **openSUSE/SUSE (`zypper`)**: openSUSE Tumbleweed

Andere Distributionen dieser Familien funktionieren möglicherweise ebenfalls.

- Immutable Fedora-Varianten (Bazzite, Silverblue, Kinoite): Fehlende Pakete
  werden per `rpm-ostree` gelayert, was einen Neustart erfordern kann.
- Das Steam Deck wird nicht unterstützt. Für den Deck gibt es das unabhängige
  Projekt [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (Steam-basierter Installer mit eigenem gepatchten Proton-Runner), das Teile
  dieses Projekts inspiriert hat.
- Integrierte GPUs werden unterstützt; eine dedizierte Grafikkarte ist nicht
  erforderlich. Das Setup installiert die Mesa- und Vulkan-Pakete, prüft die
  GPU aber nicht. Mit dem proprietären NVIDIA-Treiber werden zusätzlich die
  32-Bit-Treiberbibliotheken benötigt (zum Beispiel
  `xorg-x11-drv-nvidia-libs.i686` aus RPM Fusion).
- Administrationsrechte sind erforderlich: Die Pakete werden über Polkit
  (`pkexec`) installiert.
- Eine grafische Sitzung ist erforderlich: Das Spiel wird über Lutris
  gestartet.

Lutris selbst wird vom Setup installiert; ein systemweites Wine ist nicht
nötig. Alle Befehle als normaler Benutzer ausführen, nicht als root.

<details>
<summary>Screenshots</summary>

| Distribution | Desktop | Screenshot |
| --- | --- | --- |
| Fedora 45 | GNOME | ![Launcher unter Fedora 45 GNOME](docs/launcher-fedora-gnome.png) |
| Fedora 45 | KDE Plasma | ![Launcher unter Fedora 45 KDE Plasma](docs/launcher-fedora-kde.png) |
| Ubuntu 26.04 LTS | GNOME | ![Launcher unter Ubuntu 26.04 LTS GNOME](docs/launcher-ubuntu-gnome.png) |
| Arch Linux | KDE Plasma | ![Launcher unter Arch Linux KDE Plasma](docs/launcher-arch-kde.png) |
| openSUSE Tumbleweed | GNOME | ![Launcher unter openSUSE Tumbleweed GNOME](docs/launcher-suse-gnome.png?v=2) |
| CachyOS | KDE Plasma | ![Launcher unter CachyOS KDE Plasma](docs/launcher-cachyos-kde.png) |
| Manjaro | KDE Plasma | ![Launcher unter Manjaro KDE Plasma](docs/launcher-manjaro-kde.png) |
| Pop!_OS | COSMIC | ![Launcher unter Pop!_OS COSMIC](docs/launcher-popos-cosmic.png) |
| Nobara | KDE Plasma | ![Launcher unter Nobara KDE Plasma](docs/launcher-nobara-kde.png) |
| Bazzite | KDE Plasma | ![Launcher unter Bazzite KDE Plasma](docs/launcher-bazzite-kde.png) |

</details>

## Installation

### Schnellinstallation

Auf einem frischen System genügt ein Befehl:

```bash
curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
```

Er klont das Repository nach `~/swg-infinity-linux` (oder aktualisiert einen
vorhandenen Klon) und startet das Setup. Beim Installieren der Systempakete
erscheint eine Passwortabfrage. Das Skript kann vorab als
[install.sh](install.sh) nachgelesen werden; ein anderes Zielverzeichnis wird
mit `SWG_INSTALL_DIR` festgelegt.

Anschließend das Spiel starten:

```bash
cd ~/swg-infinity-linux && ./bin/swg-infinity start
```

Im Launcher anmelden, die Galaxie **SWG Infinity** auswählen und den Charakter
wählen:

| Galaxie auswählen | Charakter auswählen |
| --- | --- |
| ![Galaxie SWG Infinity auswählen](docs/game-galaxy-selection.png) | ![Charakter auswählen](docs/game-character-selection.png) |

### Manuelle Installation

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
./bin/swg-infinity setup
```

### Was das Setup macht

Das Setup installiert alles außer den Systempaketen im Home-Verzeichnis:

1. Installiert Lutris und die benötigten Pakete, einschließlich 32-Bit-
   Bibliotheken für Grafik, Vulkan, GnuTLS und glibc.
2. Lädt den gepinnten Runner `SWG-Proton-11.0-13-patched` herunter und prüft
   seine SHA-256-Summe.
3. Installiert UMU, falls nötig, und prüft seine SHA-256-Summe.
4. Erstellt einen 64-Bit-Wine-Prefix unter `~/Games/swg-infinity` über UMU
   und Proton. Bei diesem ersten Einsatz lädt UMU die Steam-Runtime herunter
   (rund 700 MB).
5. Lädt den Infinity Launcher herunter.
6. Entpackt die Launcher- und Anti-Cheat-Dateien in den Prefix.
7. Lädt die gepinnte WebView2 Fixed Version Runtime herunter, prüft ihre
   SHA-256-Summe und stellt sie dem Launcher bereit.
8. Lädt die Spiel-Dateien von SWG Live herunter und prüft jede Datei per MD5.
9. Trägt das Spiel mit den benötigten Einstellungen in Lutris ein.
10. Prüft die Installation.

Das Setup kann wiederholt werden; bereits installierte Komponenten werden
übersprungen.

| Komponente | Speicherort |
| --- | --- |
| Wine-Prefix | `~/Games/swg-infinity` |
| Runner | `~/.local/share/lutris/runners/wine/SWG-Proton-11.0-13-patched` |
| UMU | `~/.local/share/lutris/runtime/umu/umu-run` |
| Steam-Runtime | `~/.local/share/umu` |
| WebView2-Runtime | `~/.local/share/swg-infinity/webview2-fixed` |
| Download-Cache | `~/.cache/swg-infinity-linux` |
| Status und TLS-Zertifikate | `~/.local/state/swg-infinity-linux` |

### Die Komponenten

- **SWG-Proton** ist ein Proton-Build auf Basis von Proton 11.0-13 (dwproton)
  mit einem Wine-Patch, der verhindern soll, dass der Launcher beim Schließen
  seines Fensters abstürzt.
- **WebView2** ist die Browserkomponente von Microsoft, die der Launcher für
  seine Oberfläche verwendet. Das Setup stellt eine gepinnte Version der
  WebView2 Fixed Version Runtime bereit. Das weiße Launcher-Fenster wurde
  letztlich durch die Initialisierung eines frischen Wine-Prefixes über
  UMU/Proton behoben; ein direkt mit Wine angelegter Prefix kann das Fenster
  weiß lassen, und allein der Wechsel der WebView2-Version half nicht.
  Bestehende Prefixe werden nicht automatisch migriert.
- **UMU** ist ein Runtime-Verwalter, der Proton außerhalb von Steam ausführt.
  Das Setup legt damit den Wine-Prefix zusammen mit der Steam-Runtime an, die
  Proton erwartet; Lutris startet den Launcher ebenfalls über UMU.

### UMU von Hand installieren

Das Setup installiert UMU automatisch, falls nötig. Um UMU von Hand zu
installieren, das Release herunterladen, beide SHA-256-Summen prüfen und den
Launcher installieren:

```bash
curl -fLO https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar
# Archiv-SHA256, erwartet: eb590691841f7fad3fc3ad8fd5db4ccb87849fe7948e62b28ece7a4ee48cc851
sha256sum umu-launcher-1.4.4-zipapp.tar
tar -xf umu-launcher-1.4.4-zipapp.tar
# Launcher-SHA256, erwartet: d0005a58602041229cc467dab03dc0c0b9e8cce09a8145b16b7683244cf17804
sha256sum umu/umu-run
install -Dm755 umu/umu-run ~/.local/bin/umu-run
```

Ein `umu-run` unter `~/.local/bin` wird automatisch gefunden. Ein anderer Pfad
lässt sich mit `SWG_UMU_RUN` festlegen.

## Bedienung

Die Befehle werden im Repository-Verzeichnis ausgeführt. Das Setup legt
außerdem die Verknüpfung `~/.local/bin/swg-infinity` an, sofern dort noch keine
Datei existiert; damit funktionieren die Befehle aus jedem Verzeichnis, sofern
`~/.local/bin` im `PATH` liegt.

| Befehl | Funktion |
| --- | --- |
| `./bin/swg-infinity setup` | Führt das komplette Setup aus (Erstinstallation oder Reparatur) |
| `./bin/swg-infinity start` | Startet den lokalen Proxy und den Launcher über Lutris |
| `./bin/swg-infinity update` | Aktualisiert Runner, UMU, Launcher, WebView2-Runtime, Spiel-Dateien und Lutris-Eintrag |
| `./bin/swg-infinity sync` | Prüft die Spiel-Dateien per MD5 und lädt fehlende oder geänderte nach |
| `./bin/swg-infinity doctor` | Prüft die Installation und listet Fehler |
| `./bin/swg-infinity check` | Prüft die Voraussetzungen, ohne etwas zu ändern |
| `./bin/swg-infinity scale` | Zeigt oder ändert die Launcher-Skalierung |
| `./bin/swg-infinity hide-clutter` | Blendet Wine-Hilfseinträge (WordPad, Minesweeper, ...) im Anwendungsmenü aus |
| `./bin/swg-infinity version` | Zeigt die installierte Version |
| `./bin/swg-infinity self-update` | Aktualisiert dieses Werkzeug per `git pull` |
| `./bin/swg-infinity steam-add` | Trägt das Spiel in Steam als Nicht-Steam-Spiel ein |
| `./bin/swg-infinity uninstall` | Entfernt die Installation |

Vor dem ersten Setup meldet `check` auch Programme als fehlend, die das Setup
selbst installiert.

`make` stellt diese Ziele bereit: `setup`, `update`, `start`, `sync`,
`doctor`, `check`, `version`, `hide-clutter` und `test`.

### Steam-Verknüpfung

`./bin/swg-infinity steam-add` trägt SWG Infinity in Steam als Nicht-Steam-Spiel
ein. Steam startet nur den Befehl `start`; das Spiel läuft weiterhin über
Lutris. Läuft Steam, fragt der Befehl, ob es geschlossen werden soll, und
startet es danach wieder. Vor jeder Änderung wird eine Sicherung von
`shortcuts.vdf` angelegt; ein erneuter Aufruf aktualisiert den Eintrag. Das
Repository darf danach nicht verschoben werden. Der Befehl setzt außerdem ein
Icon und Bilder für die Steam-Bibliothek.

Flatpak-Steam wird nicht unterstützt: Es läuft in einer Sandbox, in der
Host-Binaries wie Lutris und dieses Werkzeug nicht erreichbar sind.

### Lutris-Spielprofil

Das Spiel wird in Lutris mit dem `wine`-Runner und den folgenden Einstellungen
eingetragen. `setup`, `update` und `start` schreiben dieses Profil erneut;
manuelle Änderungen daran werden also überschrieben.

- Als Wine-Version dient der gepinnte Runner.
- fsync ist deaktiviert (`fsync: false`, `PROTON_NO_FSYNC=1`, `WINEFSYNC=0`).
- `MouseWarpOverride` ist auf `disable` gesetzt.
- Die Launcher-Oberfläche verwendet die gepinnte WebView2-Runtime;
  zusätzliche WebView2-Argumente werden nicht gesetzt. Siehe [Launcher zu
  klein / Skalierung](TROUBLESHOOTING.de.md#launcher-zu-klein--skalierung).
- HTTP- und HTTPS-Anfragen werden an den lokalen Proxy geleitet
  (`127.0.0.1:18080`).
- `WAYLAND_DISPLAY` wird geleert, damit Wine XWayland statt des nativen
  Wayland-Treibers verwendet.

### Konfiguration

Maschinenspezifische Einstellungen gehören in `config/local.env`. Die Datei
wird nicht in Git eingecheckt:

```bash
cp config/local.env.example config/local.env
```

| Variable | Zweck | Standard |
| --- | --- | --- |
| `SWG_PREFIX` | Pfad des Wine-Prefix | `~/Games/swg-infinity` |
| `SWG_WINE_VERSION` | Name des Runner-Verzeichnisses | `SWG-Proton-11.0-13-patched` |
| `SWG_LUTRIS_RUNNER_DIR` | Verzeichnis mit den Runnern | `~/.local/share/lutris/runners/wine` |
| `SWG_AUTO_UPDATE_CHECK` | `false` deaktiviert die Update-Abfrage beim Start | `true` |
| `SWG_LAUNCHER_SCALE` | Skalierung von Launcher und Spiel | nicht gesetzt (1.0) |

Alle weiteren Standardwerte stehen in [config/default.env](config/default.env);
[config/local.env.example](config/local.env.example) zeigt die wichtigsten
Overrides.

Die Datei wird von der Shell gelesen: `${HOME}` statt `~` verwenden und Pfade
mit Leerzeichen in Anführungszeichen setzen.

## Launcher-Skalierung

Auf Displays mit hoher Pixeldichte kann der Launcher zu klein sein. `scale`
legt seine Größe dauerhaft fest. Standardmäßig ist kein Wert gesetzt, was 1.0
entspricht:

```bash
./bin/swg-infinity scale          # aktuellen Wert anzeigen
./bin/swg-infinity scale 1.5      # zum Beispiel 1.25, 1.5 oder 2.0
./bin/swg-infinity scale reset    # zurück auf 1.0
```

Der Wert gilt für den gesamten Wine-Prefix und vergrößert daher Launcher und
Spiel gemeinsam. Eine Skalierung nur für den Launcher gibt es nicht. Soll das
Spiel klein bleiben, den Wert zurücksetzen und stattdessen Auflösung und
Größe der Oberfläche in den Spieloptionen anpassen. Details und die
Launcher-Einstellungen für die Größe des Spiels stehen in der
[Fehlerbehebung](TROUBLESHOOTING.de.md#launcher-zu-klein--skalierung).

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

## Updates und Deinstallation

### Update-Abfrage beim Start

![Update-Dialog beim Start über Steam](docs/update-dialog.png)

Bevor das Spiel startet, prüft `start` bis zu acht Sekunden lang, ob das
Repository neue Commits enthält, und fragt, ob aktualisiert werden soll. Ohne
Netzwerkzugang, mit lokalen Änderungen im Repository oder ohne Möglichkeit,
einen Dialog anzuzeigen, startet das Spiel ohne Rückfrage. Die Abfrage lässt
sich mit `SWG_AUTO_UPDATE_CHECK=false` in `config/local.env` abschalten.

Nach einem Update `./bin/swg-infinity update` ausführen, falls sich die
Version von Runner oder Launcher geändert hat.

### Spielkomponenten aktualisieren

`./bin/swg-infinity update` führt diese Schritte aus:

1. Prüft den gepatchten `SWG-Proton-11.0-13-patched`-Runner; eine vorhandene
   Installation bleibt unverändert.
2. Prüft UMU und installiert es, wenn es fehlt oder nicht funktioniert.
3. Prüft den Wine-Prefix; ein unvollständiger Prefix wird über UMU initialisiert.
4. Lädt den aktuellen Infinity Launcher herunter; eine neue Datei ersetzt
   nur die vorhandene Launcher-Installation.
5. Prüft die gepinnte WebView2-Runtime und aktualisiert sie bei einer
   Versionsänderung.
6. Lädt das aktuelle SWG-Manifest über Linux `curl` herunter.
7. Prüft alle Spiel-Dateien per MD5 und lädt nur neue oder geänderte Dateien
   erneut herunter.
8. Aktualisiert die Lutris-Konfiguration.

Der Launcher kann Spiel-Updates auch selbst über den lokalen Proxy
herunterladen. Scheitert das, lädt `./bin/swg-infinity sync` die Spiel-Dateien
direkt.

### Deinstallation

```bash
./bin/swg-infinity uninstall                # fragt vorher nach
./bin/swg-infinity uninstall --yes          # ohne Rückfrage
./bin/swg-infinity uninstall --keep-prefix  # Prefix inkl. Spiel-Dateien behalten
./bin/swg-infinity uninstall --keep-cache   # Download-Cache behalten
```

`uninstall` entfernt den Lutris-Eintrag, die Steam-Verknüpfung, den Runner,
die WebView2-Runtime, die lokalen TLS-Zertifikate, die vom Setup angelegte
Verknüpfung `~/.local/bin/swg-infinity`, den Wine-Prefix mit den Spiel-Dateien
und den Download-Cache. Es wird nicht alles entfernt: Das Repository,
`config/local.env`, die Systempakete, UMU und die Steam-Runtime unter
`~/.local/share/umu` bleiben erhalten (siehe
[Bekannte Einschränkungen](#bekannte-einschränkungen)).

## Fehlerbehebung

Zuerst eine Prüfung ausführen:

```bash
./bin/swg-infinity doctor
```

Ausführliche Lutris-Logs liefert `lutris -d`. Die Logs von Launcher und Lutris
liegen in den jeweiligen Programmdaten.

| Problem | Lösung |
| --- | --- |
| Das Launcher-Fenster bleibt weiß | Siehe [Weiße Launcher-Oberfläche](TROUBLESHOOTING.de.md#weiße-launcher-oberfläche) |
| Der Launcher meldet `CDN_UNAVAILABLE` oder abgebrochene Downloads | Das Spiel mit `./bin/swg-infinity start` starten, damit der Launcher den lokalen Proxy verwendet, oder `./bin/swg-infinity sync` ausführen. Siehe [Launcher meldet CDN-Fehler](TROUBLESHOOTING.de.md#launcher-meldet-cdn-fehler-beim-spiel-download) |
| Die UMU-Installation schlägt fehl | Siehe [UMU-Installation schlägt fehl](TROUBLESHOOTING.de.md#umu-installation-schlägt-fehl) |
| Launcher oder Spiel haben die falsche Größe | Siehe [Launcher-Skalierung](#launcher-skalierung) und [Spiel zu klein oder zu groß](TROUBLESHOOTING.de.md#spiel-zu-klein-oder-zu-groß-zoom-im-spiel) |
| Der Mauszeiger ist im Launcher versetzt oder falsch (z. B. Doppelpfeil) | Siehe [Mauszeiger im Launcher falsch](TROUBLESHOOTING.de.md#mauszeiger-im-launcher-falsch-versetzt-unsichtbar-oder-doppelpfeil) |
| Netzwerktest meldet `Request timed out` für den Game Login Server | Fehlalarm, wenn der Server kein ICMP-Ping beantwortet; siehe [Netzwerktest: Game Login Server meldet Request timed out](TROUBLESHOOTING.de.md#netzwerktest-game-login-server-meldet-request-timed-out) |

## Bekannte Einschränkungen

- Vollständige vorhandene Wine-Prefixe bleiben unverändert; eine automatische
  Migration gibt es nicht. Ein unvollständiger Prefix kann erneut über UMU
  initialisiert werden und sich dabei verändern, vorhandene Daten werden aber
  nicht gelöscht. Um die aktuelle Konfiguration für den Launcher zu bekommen,
  einen neuen Prefix anlegen, wie unter
  [Weiße Launcher-Oberfläche](TROUBLESHOOTING.de.md#weiße-launcher-oberfläche)
  beschrieben.
- Ein unvollständiger Proton-Runner wird nicht automatisch repariert. Fehlt
  `proton`, bricht `setup` mit einem Fehler ab, statt den Runner zu ersetzen.
- `uninstall` behält die UMU-Installation im Lutris-Runtime-Verzeichnis, da
  Lutris sie mit anderen Spielen teilen kann. Auch die Steam-Runtime unter
  `~/.local/share/umu` (rund 700 MB mit dem gepinnten Runner, mehr wenn weitere
  Proton-Versionen genutzt werden) und der UMU-Cache unter `~/.cache/umu`
  bleiben erhalten. Diese Verzeichnisse selbst löschen, sobald kein anderes
  Spiel sie mehr braucht.
- Downloads sind nicht gesperrt. `setup`, `update` und `start` nicht parallel
  ausführen.

## Sicherheit und Datenschutz

**Lokaler Proxy.** `start` startet einen Proxy auf `127.0.0.1:18080`. Er ist
nur von diesem Rechner aus erreichbar und wird beendet, sobald der Launcher
schließt. Er akzeptiert ausschließlich Verbindungen zu
`updater.swginfinity.com`, `api2.swginfinity.com` und
`repo.steampowered.com` und weist alles andere ab. Spiel-Datei-URLs aus dem
Manifest müssen HTTPS und einen dieser Hosts oder `cdn.swginfinity.com`
verwenden. Der Launcher ist so konfiguriert, dass er Manifest-, Update- und
Spiel-Datei-Anfragen über diesen Proxy sendet.

**Lokales Zertifikat.** Der Proxy verwendet eine Zertifizierungsstelle, die auf
diesem Rechner erzeugt wird. Sie ist nur innerhalb des Wine-Prefix des Spiels
vertrauenswürdig, nicht im System und nicht im Browser. Die Schlüssel liegen
mit eingeschränkten Rechten unter `~/.local/state/swg-infinity-linux/tls` und
werden von `uninstall` entfernt.

**Downloads.** Runner, UMU und WebView2-Runtime werden vor der Installation
gegen fest hinterlegte SHA-256-Summen geprüft. Spiel-Dateien werden gegen die
MD5-Summen im SWG-Manifest geprüft. Der Launcher selbst wird über HTTPS vom
Update-Server von SWG Infinity geladen.

**Netzwerkzugriff.** Die Skripte greifen nur zum Herunterladen dieser
Komponenten, der Spiel-Dateien und der Steam-Runtime auf das Internet zu, zum
Laden des Steam-Icons (nur bei `steam-add`) und zum Prüfen, ob es Updates für
dieses Repository gibt. Es werden keine Nutzungsdaten gesammelt oder gesendet.

**Änderungen am System.** Neben den Dateien im Home-Verzeichnis installiert das
Setup die Systempakete mit `dnf` (Fedora), `apt` (Debian/Ubuntu), `pacman`
(Arch) oder `zypper` (openSUSE/SUSE), aktiviert auf Debian/Ubuntu die
32-Bit-Architektur i386
(`dpkg --add-architecture i386`), aktiviert auf Arch bei Bedarf das
`multilib`-Repository in `/etc/pacman.conf` und trägt das Spiel in die
Lutris-Datenbank ein. Nur `steam-add` verändert die Datei `shortcuts.vdf` von
Steam, zuvor wird eine Sicherung angelegt.

## Sicherheit

Siehe [SECURITY.de.md](SECURITY.de.md) für die Verifikation von Downloads,
Speicherorte für Daten und Schlüssel sowie Meldung von Schwachstellen.

## Support und Feedback

Fehlerberichte und Fragen sind in den
[GitHub-Issues](https://github.com/hoak2/swg-infinity-linux/issues) willkommen.
Für vermutete Sicherheitslücken bitte kein öffentliches Issue öffnen, sondern
privat melden, wie in [SECURITY.de.md](SECURITY.de.md#sicherheitsproblem-melden)
beschrieben.

Bei einem Fehlerbericht bitte die Ausgabe von `./bin/swg-infinity version` und
`./bin/swg-infinity doctor`, die Distribution und den Desktop sowie die
relevanten Log-Zeilen angeben.

## Mitwirken

Siehe [CONTRIBUTING.md](CONTRIBUTING.md) (englisch) für Entwicklungsumgebung,
Konventionen und Release-Checkliste. Kurzfassung: auf einem `feature/*`-Branch
von `develop` entwickeln, englische und deutsche Doku synchron halten, einen
Changelog-Eintrag unter `## Unreleased` ergänzen und die Tests laufen lassen.

## Entwicklung und Tests

- [CHANGELOG.md](CHANGELOG.md) listet alle Änderungen pro Release.
- [docs/TESTPLAN.de.md](docs/TESTPLAN.de.md) beschreibt den Testplan und die
  Test-VMs.
- [TROUBLESHOOTING.de.md](TROUBLESHOOTING.de.md) behandelt bekannte Probleme
  und Lösungen.

Die lokalen Prüfungen im Repository-Verzeichnis ausführen:

```bash
bash tests/run.sh
python3 tests/proxy_loopback.py
python3 tests/check_docs.py
```

## Lizenz und Drittanbieter-Komponenten

Release-Assets (Runner, WebView2-Paket) werden unverändert und ohne Gewähr
weitergegeben; Quellen, Lizenzen und Build-Verweise stehen in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

### Lizenz

Die Skripte in diesem Repository stehen unter der [MIT-Lizenz](LICENSE).

### Drittanbieter-Komponenten

Das Setup lädt die folgenden Komponenten herunter oder verteilt sie weiter.
Sie behalten ihre eigenen Lizenzen. Die Lizenztexte und Hinweise stehen in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

| Komponente | Lizenz | Quelle |
| --- | --- | --- |
| Runner `SWG-Proton-11.0-13-patched` | MIT (Build von Einharr); enthält Proton, Wine, DXVK und vkd3d-proton unter ihren Lizenzen | Wird mit dem Release `v1.0.1` weitervertrieben |
| WebView2 Fixed Version Runtime | Microsoft-Lizenz, siehe [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt) | Wird mit dem Release `v1.0.1` weitervertrieben |
| UMU (umu-launcher) | GPLv3 | Wird vom offiziellen GitHub-Release heruntergeladen |
| Steam Linux Runtime | Valve | Wird von UMU heruntergeladen |
| Infinity Launcher und Spiel-Dateien | SWG Infinity | Werden von den offiziellen Servern heruntergeladen |

### Danksagung

- **[Einharr](https://github.com/Einharr)** – für den gepatchten Proton-Runner
  und das verkleinerte Paket der WebView2-Runtime aus
  [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (MIT-Lizenz). Der Runner ist Einharrs Build `SWG-Proton-1-test1`, umbenannt
  in `SWG-Proton-11.0-13-patched`.
- **Microsoft** – für die WebView2-Runtime (Fixed Version Runtime, Microsoft
  Edge WebView2). Der Lizenzhinweis liegt als
  [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt) bei; siehe auch die
  [WebView2-Dokumentation](https://developer.microsoft.com/en-us/microsoft-edge/webview2).
- **SWG Infinity** – [swginfinity.com](https://swginfinity.com)
- **SWGEmu** – für das Emulator-Projekt und seine Community:
  [swgemu.com](https://www.swgemu.com)
- **Grumic** – für die Community-Anleitung im SWG-Infinity-Discord mit der
  historischen Ausgangskonfiguration (GE-Proton, deaktiviertes fsync,
  WebView2). GE-Proton ist für dieses Setup nicht erforderlich.
- Valve (Proton), GloriousEggroll, das Projekt
  [umu-launcher](https://github.com/Open-Wine-Components/umu-launcher),
  Lutris und das Wine-Projekt.

### Über dieses Projekt

Dieses inoffizielle Community-Projekt installiert und startet den
SWG-Infinity-Launcher unter Linux. Es steht in keiner Verbindung zu SWG
Infinity oder SWGEmu. Entwickelt mit Hilfe von GitHub Copilot.
