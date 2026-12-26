# Sicherheit

Dieses Dokument beschreibt das sicherheitsrelevante Verhalten von
`swg-infinity-linux`: was heruntergeladen wird, wo Daten liegen, wann erhöhte
Rechte nötig sind und wie sich ein Release überprüfen lässt.

## Was das Werkzeug tut (und nicht tut)

- Es ist ein **Shell-/Python-Installer und Launcher-Wrapper**. Es liefert keine
  eigene Spiel-Binärdatei mit; es lädt den offiziellen SWG-Infinity-Launcher von
  `updater.swginfinity.com` herunter und startet ihn über einen gepinnten
  Proton-Runner.
- Es **startet Spiel und Launcher niemals als root**. Erhöhte Rechte
  (`pkexec` / passwortloses `sudo`) werden nur zur Installation von
  Systempaketen verwendet.
- Es sammelt oder überträgt keine Telemetrie. Netzwerkzugriffe sind begrenzt auf:
  - `updater.swginfinity.com`, `api2.swginfinity.com` und
    `cdn.swginfinity.com` (Manifest, Launcher-Updates und Spieldateien, über
    den lokalen TLS-Proxy)
  - `repo.steampowered.com` (vom Launcher über den lokalen TLS-Proxy
    angefragt) und die von UMU geladene Steam Linux Runtime
  - GitHub-Releases (`github.com/hoak2/swg-infinity-linux`, Runner-, WebView2-
    und UMU-Assets), der Git-Fetch für den Update-Hinweis und das Steam-Icon
    (nur bei Nutzung von `steam-add`)

## Lokaler TLS-Proxy

`scripts/tls-proxy.py` lauscht nur auf `127.0.0.1:18080` und beendet TLS mit
einer selbstsignierten Zertifizierungsstelle, die im State-Verzeichnis liegt
(`$SWG_XDG_STATE_HOME/swg-infinity-linux/tls/`, Modus `0700`). CA-Schlüssel und
Server-Schlüssel werden mit Modus `0600` geschrieben. Der Proxy leitet nur
Anfragen an die erlaubten Upstream-Hosts weiter (`updater.swginfinity.com`,
`api2.swginfinity.com`, `repo.steampowered.com` und für Spiel-Datei-URLs aus
dem Manifest `cdn.swginfinity.com`); er fungiert nicht als allgemeines Relay.

Das Wine-Prefix wird (über `prepare-tls-proxy.py`) so konfiguriert, dass es
dieser CA vertraut, damit die HTTPS-Anfragen des Infinity-Launchers lokal für
Caching und Wiederaufnahme abgefangen werden können. Über den Proxy verlässt
nichts die Maschine, was nicht ohnehin an `updater.swginfinity.com` gesendet
worden wäre.

## Downloads und Integritätsprüfung

Jedes heruntergeladene Archiv wird vor der Verwendung gegen einen gepinnten
SHA-256 geprüft:

- Proton-Runner: `SWG_PROTON_ARCHIVE_SHA256` (und `SWG_PROTON_URL`)
- UMU-Launcher: `SWG_UMU_ARCHIVE_SHA256` (Archiv) und `SWG_UMU_RUN_SHA256`
  (die Datei `umu-run` darin)
- WebView2-Runtime: `SWG_WEBVIEW2_ARCHIVE_SHA256`
- Infinity-Launcher: Abgleich mit dem in
  `${SWG_STATE_DIR}/launcher-installed.sha256` gespeicherten Hash

Stimmt eine Prüfsumme nicht, bricht Setup ab und die Teil-Datei wird gelöscht.
Diese Prüfungen nicht deaktivieren. Wer die Assets spiegelt, muss die
SHA-256-Werte synchron halten oder in `config/local.env` überschreiben.

UMU wird atomar installiert (Temporärdatei + Rename) und nach der Installation
erneut geprüft; eine verwaltete Kopie, deren Bytes nicht mehr zur gepinnten
Prüfsumme passen, wird automatisch neu installiert.

## Datenorte

| Pfad | Inhalt |
|---|---|
| `${SWG_PREFIX}` (Standard `~/Games/swg-infinity`) | Wine-Prefix, Launcher, Spieldateien |
| `${SWG_XDG_STATE_HOME}/swg-infinity-linux` | TLS-CA/Schlüssel, Installations-Marker, Launcher-Hash |
| `${SWG_XDG_CACHE_HOME}/swg-infinity-linux` | Heruntergeladene Archive und Spieldatei-Cache |
| `${SWG_XDG_DATA_HOME}/lutris` | Lutris-Datenbank und Spiel-Konfiguration |
| `~/.local/share/applications/swg-infinity.desktop` | Desktop-Eintrag (optional) |

Das Wine-Prefix kann Anmeldedaten enthalten, die der Infinity-Launcher speichert
(Login-Token). Das Prefix-Verzeichnis wie jedes andere Spiel-Prefix behandeln:
nicht weitergeben; bei der Übergabe eines Rechners `uninstall` nutzen (Prefix
kann behalten oder gelöscht werden).

## Unveränderliche / atomare Distributionen

Auf Fedora Atomic, Bazzite, Silverblue und Kinoite werden fehlende Pakete mit
`rpm-ostree` geschichtet, was einen Neustart erfordert. Das Werkzeug ändert das
laufende System-Image nie direkt; es reiht nur das Schichten ein, stoppt und
bittet um Neustart und erneutes Ausführen von Setup.

## Release überprüfen

Releases werden als Git-Tags auf `develop` veröffentlicht. Zur Überprüfung eines
Checkouts:

```bash
cd ~/swg-infinity-linux
git log --oneline -1
git status --porcelain   # sollte leer sein
bash tests/run.sh        # muss "All tests passed." ausgeben
```

Runner- und WebView2-Assets sind in `config/default.env` per SHA-256 gepinnt;
vor der Ausführung von Setup auf einer neuen Maschine mit den Werten in den
Release-Notes abgleichen.

## Sicherheitsproblem melden

Bitte keine öffentlichen Issues für vermutete Schwachstellen erstellen. Das
private Melden von Schwachstellen auf GitHub im Reiter "Security" ("Report a
vulnerability") nutzen; für Nicht-Sicherheitsfragen siehe den
[Support-Abschnitt](README.de.md#support-und-feedback). Die Ausgabe von
`./bin/swg-infinity version` und `./bin/swg-infinity doctor` sowie relevante
Zeilen aus `${SWG_XDG_STATE_HOME}/swg-infinity-linux/` beifügen. Die
TLS-Privatschlüssel (`*.key`) und das Wine-Prefix nicht anhängen.