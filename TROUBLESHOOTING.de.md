[English](TROUBLESHOOTING.md) | **Deutsch**

# Fehleranalyse

## Weiße Launcher-Oberfläche

**Ursache:** Die Evergreen-WebView2-Installation aus Winetricks funktioniert
mit dem Launcher nicht zuverlässig und kann eine weiße Oberfläche erzeugen.

**Lösung:** Das Projekt verwendet eine gepinnte WebView2-Runtime. Der Pfad wird über
`WEBVIEW2_BROWSER_EXECUTABLE_FOLDER` an den Launcher übergeben.

Ein Prefix, das nur mit `wineboot`/`wine cmd /c exit` erstellt wurde, kann die
Launcher-Oberfläche ebenfalls weiß lassen. Neue Prefixe werden deshalb über
UMU/Proton (`umu-run`) initialisiert. Fehlt die UMU-Runtime, bricht das Setup
mit einem Fehler ab, statt still auf reines Wine zurückzufallen. Vollständige
bestehende Prefixe bleiben unverändert. Ein unvollständiger Prefix (eine der
`*.reg`-Dateien fehlt) wird mit Warnung und ohne Löschen von Daten erneut über
UMU initialisiert. Für einen neuen Prefix z. B. in `config/local.env` ein
anderes `SWG_PREFIX` setzen und das Setup erneut ausführen. Die Spiel-Dateien
bleiben im alten Prefix. Das Setup lädt das Spiel daher erneut vollständig in
den neuen Prefix herunter, sofern der Ordner `drive_c/SWG Infinity` nicht
zuvor aus dem alten Prefix übernommen wird; vorhandene Dateien werden dann per
MD5 geprüft statt geladen.

Der gepatchte Runner `SWG-Proton-11.0-13-patched` ist ein eigener Fix: Er enthält
einen Wine-ole32-Patch (keine Referenz auf das registrierte Drop-Target), der
einen Absturz in `RevokeDragDrop` beim Schließen des Launcher-Fensters verhindert.

## UMU-Installation schlägt fehl

`setup` installiert UMU automatisch aus dem offiziellen Release und prüft die
SHA-256-Summe. Schlägt das fehl, Internetverbindung prüfen und ein beschädigtes
Cache-Archiv unter `~/.cache/swg-infinity-linux/` entfernen, dann das Setup
erneut ausführen. Eine manuelle Installation ist in der README beschrieben.
Die RPMs aus dem UMU-Release lassen sich auf Fedora 45 nicht installieren (sie
erwarten eine ältere Python-ABI).

## Prefix-Erstellung scheitert mit Container-Runtime-Fehler

**Beobachtung:** `setup` bricht beim Erstellen des Wine-Prefix ab und im Log
steht `Failed to match ... with a container runtime`.

**Ursache:** Es wird ein veralteter systemweiter UMU-Launcher verwendet statt
der gepinnten Version, mit der dieses Projekt getestet ist (UMU 1.4.4).

**Lösung:** Die gepinnte UMU verwenden: `SWG_UMU_RUN` in `config/local.env`
auf `${HOME}/.local/share/lutris/runtime/umu/umu-run` setzen und `setup`
erneut ausführen. Das Setup installiert die gepinnte UMU dort, wenn keine UMU
gefunden wird; eine bereits funktionierende systemweite UMU wird behalten –
und kann eben die veraltete sein.

## Launcher startet nicht: Lutris meldet fehlendes DXVK, VKD3D, NVAPI oder D3D Extras

**Beobachtung:** Lutris bricht ab mit `No path can be generated for DXVK
because no version information is available` (oder VKD3D, DXVK-NVAPI,
D3D Extras).

**Ursache:** Eine frische Lutris-Installation hat noch keine ihrer
Runtime-Komponenten; Lutris lädt sie beim ersten grafischen Start herunter.

**Lösung:** Lutris einmal in einer Grafiksitzung starten und die Komponenten
herunterladen lassen – oder ohne GUI installieren:

```bash
python3 scripts/lutris-runtime.py
```

Danach SWG Infinity erneut starten.

## Launcher meldet CDN-Fehler beim Spiel-Download

**Beobachtung:** Der Launcher meldet wiederholt
`CDN_UNAVAILABLE` beziehungsweise unterbrochene Downloads. Gleichzeitig
erreichen Linux `curl`, DNS und die SWG-CDN-Endpunkte den Server korrekt.

**Ursache:** Die Windows-/reqwest-HTTPS-Schicht des Launchers baut unter
Proton nicht zuverlässig direkte Verbindungen zum SWG-CDN auf. Dies ist kein
Schreib-, Prefix- oder Speicherplatzproblem.

**Fix:** `./bin/swg-infinity start` erstellt eine lokale Zertifizierungsstelle,
vertraut ihr im Wine-Prefix und startet einen lokalen HTTPS-Proxy. Der
Launcher nutzt diesen Proxy über die Windows-Systemproxy-Einstellungen. Der
Proxy beendet sich automatisch mit dem Launcher.

**Fallback:** `./bin/swg-infinity sync` lädt das aktuelle Manifest und alle
benötigten Dateien über Linux `curl` herunter. Jede Datei wird mit der im
Manifest angegebenen MD5-Summe geprüft. Bereits gültige Dateien werden
übersprungen; unvollständige Dateien werden mit Resume fortgesetzt.

Der Befehl wird auch automatisch von `setup` und `update` ausgeführt:

```bash
./bin/swg-infinity sync
./bin/swg-infinity doctor
```

Die Dateien liegen unter:

```text
~/Games/swg-infinity/drive_c/SWG Infinity/Live
```

## Grenzen des TLS-Fixes

Der lokale Proxy behebt die direkte Windows-/reqwest-Verbindung zum SWG-CDN.
Er ersetzt keine zukünftige Korrektur in der Launcher-/reqwest-Implementierung.
Der native Sync bleibt für Reparaturen und automatisierte Installationen
verfügbar.

## Netzwerktest: Game Login Server meldet Request timed out

**Beobachtung:** Im Launcher unter **Support → Netzwerktest** ist `API Server`
grün, `Game Login Server` aber rot mit `Request timed out.` und rund 5000 ms.

**Ursache:** Der Netzwerktest des Launchers führt nur den Windows-Befehl
`ping -n 1 -w 5000 <gameHost>` (ICMP) aus und verbindet sich nicht mit dem
Spielport. Die Game-Login-Hosts (`game.swginfinity.com` und
`tc.swginfinity.com`, zum Zeitpunkt der Prüfung beide `148.113.160.16`)
beantworten keine ICMP-Echos. Auch ein Linux-`ping` auf demselben Rechner
endet mit `100% packet loss`, während API und Dienststatus erreichbar sind.
Die Zeitüberschreitung ist daher ein Fehlalarm des Upstream-Launchers und kein
Linux-, Wine-, Proton- oder Proxy-Problem.

**Lösung:** Die Zeile Game Login Server ignorieren, solange `API Server` grün
und der Dienststatus des Spiels operational ist, und das Spiel normal starten.
Kann das Spiel selbst den Login-Server nicht erreichen, liegt tatsächlich eine
Netzwerkblockade vor. Der Test selbst lässt sich nur upstream im Launcher
korrigieren, indem er den Spielport beziehungsweise das -protokoll statt ICMP
prüft.

## Updates

Der vorgesehene Update-Prozess ist:

```bash
./bin/swg-infinity update
```

Dabei werden Runner, UMU, Launcher, gepinnte WebView2-Runtime und Spiel-Dateien
aktualisiert. Der Spiel-Sync lädt das aktuelle Manifest über Linux `curl`,
vergleicht die MD5-Summe jeder Datei mit dem Manifest und lädt ausschließlich
neue oder geänderte Dateien erneut herunter. Der Launcher selbst kann Updates
über den lokalen TLS-Proxy herunterladen.

Wenn der Launcher im UI einen Spiel-Update startet und dabei einen
CDN-/Netzwerkfehler meldet, darf der interne Vorgang nicht als
Installationsnachweis verwendet werden. Stattdessen:

1. Den Launcher schließen.
2. `./bin/swg-infinity sync` ausführen.
3. `./bin/swg-infinity doctor` ausführen.
4. Den Launcher erneut über `./bin/swg-infinity start` öffnen.

Für einen vollständigen Updatelauf einschließlich Launcher und Runtime ist
`./bin/swg-infinity update` der richtige Befehl.

## Verifizierung

`./bin/swg-infinity doctor` prüft anhand des aktuellen Manifests, dass keine
Datei fehlt und die MD5-Summen aller Dateien stimmen.

## Launcher zu klein / Skalierung

Strg + Mausrad zoomt den Launcher nur für die laufende Sitzung. Die
WebView2-Option `--force-device-scale-factor` wirkt nicht, weil der Launcher die
WebView2-Argumente selbst setzt. Gleiches gilt für
`WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` (zum Beispiel `--disable-gpu`): Die
gepinnte WebView2-Runtime gibt es nicht an `msedgewebview2.exe` weiter
(verifiziert 2026-12). Dauerhaft hilft der Wine-DPI-Wert:

```bash
./bin/swg-infinity scale 1.8
./bin/swg-infinity scale reset
```

Der Wert (`LogPixels` im Wine-Prefix) gilt für Launcher und Spiel gemeinsam
und vergrößert auch die Fenster. Eine Trennung ist nicht umgesetzt. Auf einem
Surface Pro 9 (13"-Display, 2880×1920, Desktop-Skalierung 2x), auf dem die
Skalierung eingeführt und getestet wurde, wurden 1.8 bis 2.0 als gut lesbar getestet; bei 2.0 war das
Fenster sehr groß. Läuft der Launcher beim Ändern noch, gilt der Wert erst
nach dem nächsten Start.

## Mauszeiger im Launcher falsch (versetzt, unsichtbar oder Doppelpfeil)

Liegt der Mauszeiger abseits der Stelle, auf die der Launcher reagiert, zuerst
die Desktop-Skalierung prüfen (GNOME: Einstellungen → Anzeigen → Skalierung).
Die Skalierung des Launchers ist oben beschrieben. Das Lutris-Spielprofil setzt
`MouseWarpOverride: disable` bereits, dort ist keine manuelle Änderung nötig.

Zeigt der Launcher einen falschen Mauszeiger – unsichtbar oder dauerhaft ein
senkrechter Doppelpfeil –, ist das der Wine-Bug
[#58922](https://bugs.winehq.org/show_bug.cgi?id=58922): Die
Launcher-Oberfläche läuft in `msedgewebview2.exe`, und WebView2 setzt den
Mauszeiger aus einem anderen Prozess, als dem das Fenster gehört. Wine kann
diesen Zeiger nicht anwenden und zeigt stattdessen weiter den zuletzt
gesetzten – oft den Resize-Zeiger des Fensterrahmens.

Abhilfe:

- Ein anderes Wine-Programm im selben Prefix öffnen (z. B. `notepad`), einmal
  hineinklicken und offen lassen, bis das Launcher-Fenster erscheint. Danach
  kann es geschlossen werden.
- Keinen virtuellen Wine-Desktop verwenden – dort bleibt der Resize-Zeiger
  besonders hartnäckig hängen.
- Langfristig hilft nur ein gepatchter Wine-/Proton-Runner, der auf den
  Standard-Pfeil zurückfällt (Patch im Wine-Bug). Hand-, Text- und
  Resize-Zeiger bleiben dabei der normale Pfeil, weil Wine den Zeiger des
  anderen Prozesses nicht lesen kann.

## Spiel zu klein oder zu groß (Zoom im Spiel)

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

Der Launcher hat dafür eigene Einstellungen unter **Settings → Quality of Life →
Display & Scaling**:

- **Fullscreen downscale (4K monitor / TV):** Das Spiel rendert in halber
  Auflösung und wird auf den Bildschirm hochskaliert. Die Oberfläche wirkt
  dadurch etwa doppelt so groß, die Mauskoordinaten werden automatisch
  umgerechnet. Empfohlen für 4K-Displays, funktioniert mit DXVK. Ausschalten
  stellt den vorherigen Zustand wieder her.
- **Fullscreen downscale factor:** Teiler für die Auflösung. 2.0 halbiert sie
  exakt (schärfstes Ergebnis), 1.5 vergrößert weniger, 2.5 oder 3.0 mehr.

Änderungen werden sofort gespeichert und gelten beim nächsten Spielstart.
Zusammen mit `./bin/swg-infinity scale` (siehe oben) lässt sich die Größe
anpassen.

## Xalia-Warnungen (`TaskCanceledException`) im Log

**Beobachtung:** Im Log erscheinen wiederholt Warnungen wie:

```text
WARNING: Exception ignored:
System.Threading.Tasks.TaskCanceledException: A task was canceled.
  at Xalia.Win32.CommandThread.OnBackgroundThread[T] ...
  at Xalia.Win32.AccessibleProvider.FetchLocation (System.Boolean polling) ...
```

**Ursache:** Xalia ist Wines Barrierefreiheits-Brücke (MSAA/UIA zu AT-SPI). Sie
fragt im Hintergrund-Thread wiederholt die Bildschirmposition von UI-Elementen
ab. Wird das Fenster oder Element währenddessen geschlossen, wird die Aufgabe
abgebrochen und Wine verwirft die Ausnahme absichtlich („Exception ignored").

**Lösung:** Nicht nötig – die Warnungen sind harmlos und beeinflussen Launcher,
Downloads und Spiel nicht. Sie stammen von Wine, nicht von diesem Projekt.
