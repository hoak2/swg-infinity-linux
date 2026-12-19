[English](TROUBLESHOOTING.md) | **Deutsch**

# Fehleranalyse

## Diagnose und Teststand

```bash
./bin/swg-infinity doctor
lutris -d
```

Der Setup-Status liegt unter `~/.local/state/swg-infinity-linux`. Logs können
Umgebungsvariablen oder andere sensible Daten enthalten; vor dem Teilen nur
relevante Zeilen auswählen und persönliche Daten entfernen.

Auf Fedora 45 mit KDE/Wayland und Intel UHD 630 startete der Launcher in
einem getrennten Vergleichs-Prefix mit `SWG-Proton-11.0-13-patched`. Mit dem
Proxy-Testbranch, getrenntem Cache und nach manuellem Anlegen der
Cache-Unterordner wurden der Launcher-Download abgeschlossen und das Spiel
gestartet. Eine große Datei wurde im Proxy-Cache auch per MD5 gegen das
Manifest geprüft. Ein frisches Setup und das inzwischen implementierte
automatische Anlegen der Unterordner wurden nicht end-to-end getestet.
Der Testbranch ist nicht `main`.

Der vollständige Verlauf mit Versuchen, gemessenen Ergebnissen, Branches und
offenen Fragen steht im [Diagnoseprotokoll](docs/diagnose-proxy-2026-12.md).

## Pakete und erster Lutris-Start

Fehlende i686-Bibliotheken für OpenGL, Vulkan oder GnuTLS und eine fehlende
32-Bit-FreeType-Bibliothek können den Start verhindern. Auf dem Testrechner
wurden diese nachinstalliert. Das Setup enthält jetzt FreeType für i686 und
x86_64; die vollständige Einrichtung auf einem frischen System ist noch nicht
bestätigt.

Das Setup aktualisiert vor der Installation systemweit Fedora-Pakete mit
`dnf -y upgrade --refresh`. Das soll Versionskonflikte zwischen i686- und
x86_64-Paketen vermeiden; auf dem Testrechner verschwand ein solcher Konflikt
nach einer manuellen Fedora-Aktualisierung. Schlägt das Update oder die
Installation trotzdem fehl, bricht das Setup ab. Die DNF-Meldung prüfen und
den Konflikt beheben, bevor das Setup erneut gestartet wird. Der neue
automatische Ablauf ist auf einem frischen Fedora-System noch nicht getestet.

Lutris benötigt gegebenenfalls beim ersten Start zusätzliche Downloads.
Lutris einmal öffnen und diese abschließen lassen, bevor ein Launcher-Problem
weiter eingegrenzt wird. Im Test waren Laufzeitkomponenten anfangs nicht
vollständig initialisiert; daraus folgt nicht, dass dies jede Startstörung
erklärt.

## Weiße Launcher-Oberfläche

**Ursache:** Die Evergreen-WebView2-Installation aus Winetricks funktioniert
mit dem Launcher nicht zuverlässig und kann eine weiße Oberfläche erzeugen.

**Lösung:** Das Projekt verwendet eine feste WebView2-Runtime. Der Pfad wird über
`WEBVIEW2_BROWSER_EXECUTABLE_FOLDER` an den Launcher übergeben.

Der gepatchte Runner `SWG-Proton-11.0-13-patched` ist ein eigener Fix: Er enthält
einen Wine-ole32-Patch (keine Referenz auf das registrierte Drop-Target), der
einen Absturz in `RevokeDragDrop` beim Schließen des Launcher-Fensters verhindert.
Der Runner basiert auf dwproton 11.0-13, nicht auf GE-Proton. Die ursprüngliche
Community-Anleitung nennt GE-Proton 10-34, deaktiviertes Fsync und den
WebView2-Evergreen-Bootstrapper; dieses Projekt verwendet stattdessen den
gepatchten Runner und die feste Runtime. Diese Ansätze nicht ungeprüft mischen.
Ein transparenter Launcher mit GE-Proton 10-34 im alten Prefix und ein
funktionierender Launcher in einem anderen Prefix belegen weder den Runner
noch WebView2 allein als Ursache.

Die Lutris-Konfiguration deaktiviert Fsync und Mouse Warp Override; außerdem
werden GPU-Compositing und Vulkan nur für den eingebetteten WebView2-Browser
deaktiviert, nicht für das Spiel.

## Launcher meldet CDN-Fehler beim Spiel-Download

**Beobachtung:** Der Launcher meldet wiederholt
`CDN_UNAVAILABLE` beziehungsweise unterbrochene Downloads. Gleichzeitig
erreichen Linux `curl`, DNS und die SWG-CDN-Endpunkte den Server korrekt.

**Mögliche Ursache:** Die Windows-/reqwest-HTTPS-Schicht des Launchers baut
unter Proton nicht immer direkte Verbindungen zum SWG-CDN auf. Andere Ursachen
wie Schreibfehler, fehlende Ordner oder Speicherplatz sind dadurch nicht
ausgeschlossen.

**Fix:** `./bin/swg-infinity start` erstellt eine lokale Zertifizierungsstelle,
vertraut ihr im Wine-Prefix und startet einen lokalen HTTPS-Proxy. Der
Launcher nutzt diesen Proxy über die Windows-Systemproxy-Einstellungen. Das
Startskript beendet den Proxy beim Beenden. Nach einem Abbruch können
Download-Kindprozesse weiterlaufen; dies wurde im Test beobachtet.

Die lokale CA und ihr Schlüssel liegen standardmäßig unter
`~/.local/state/swg-infinity-linux/tls`; die CA wird im Wine-Prefix
registriert, nicht systemweit installiert. Der Proxy akzeptiert die Hosts
`updater.swginfinity.com`, `api2.swginfinity.com` und
`repo.steampowered.com`. Er lädt Manifest und Spiel-Dateien mit Linux `curl`;
die Spiel-Dateien werden vor der Antwort per Manifest-MD5 geprüft.

### Wiederholte Downloads und `curl`-Fehler

Im ursprünglichen Proxy führten wiederholte Anfragen im Test zu drei
gleichzeitigen `curl`-Prozessen für dieselbe `.part`-Datei. Die resultierende
Datei war größer als die im Manifest angegebene Größe. Die genaue Ursache
der Beschädigung ist nicht abschließend bewiesen; parallele Schreibvorgänge
sind eine plausible Erklärung, warum das Verhalten zwischen Rechnern variiert.

Der Testbranch serialisiert Anfragen pro Datei und nutzt einen vom
Spielverzeichnis getrennten Cache unter
`~/.cache/swg-infinity-linux/proxy-game-lock-test`. Dort liegt eine zusätzliche
Kopie der Dateien: ausreichend freien Speicher einplanen. Der Launcher legt
seine eigenen Ordner im Prefix an, nicht die Ordner im Proxy-Cache. Der Proxy
legt fehlende Cache-Unterordner inzwischen bei Bedarf an; diese Ergänzung ist
noch nicht durchgehend mit einem frischen Download getestet.

`curl: (23)` kann auf ein Schreibproblem hinweisen; im Test fehlten
Cache-Unterordner, obwohl genügend Speicher frei war. `curl: (33)` betraf einen
Fortsetzungsversuch; ein späterer Test für Byte 0 erhielt HTTP 206. Das beweist
weder, dass jeder Fortsetzungsversuch funktioniert, noch dass der Server
grundsätzlich keine Bytebereiche unterstützt.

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

Der lokale Proxy umgeht die direkte Windows-/reqwest-Verbindung zum SWG-CDN.
Er ersetzt keine zukünftige Korrektur in der Launcher-/reqwest-Implementierung.
Der native Sync bleibt für Reparaturen und automatisierte Installationen
verfügbar.

## Updates

Der vorgesehene Update-Prozess ist:

```bash
./bin/swg-infinity update
```

Dabei werden Runner, Launcher, feste WebView2-Runtime und Spiel-Dateien
aktualisiert. Der Spiel-Sync lädt das aktuelle Manifest über Linux `curl`,
vergleicht die MD5 jeder Datei und lädt ausschließlich neue oder
geänderte Dateien erneut herunter. Der Launcher selbst kann Updates über den
lokalen TLS-Proxy herunterladen.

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

`./bin/swg-infinity doctor` führt die Dateiprüfung nur aus, wenn bereits ein
Manifest im Cache liegt. Dabei lädt `sync-game.py --check-only` zuerst das
Manifest erneut herunter und prüft dann die benötigten Dateien per MD5; ohne
gecachtes Manifest meldet `doctor` eine fehlende Synchronisierung.

## Launcher zu klein / Skalierung

Strg + Mausrad zoomt den Launcher nur für die laufende Sitzung. Die
WebView2-Option `--force-device-scale-factor` wirkt nicht, weil der Launcher die
WebView2-Argumente selbst setzt. Dauerhaft hilft der Wine-DPI-Wert:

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
