# Fehleranalyse

## Weiße Launcher-Oberfläche

**Ursache:** Die Evergreen-WebView2-Installation aus Winetricks funktioniert
mit dem Launcher nicht zuverlässig und kann eine weiße Oberfläche erzeugen.

**Lösung:** Das Projekt verwendet den gepatchten Runner
`SWG-Proton-1-test1` und eine feste WebView2-Runtime. Der Pfad wird über
`WEBVIEW2_BROWSER_EXECUTABLE_FOLDER` an den Launcher übergeben.

## Launcher meldet CDN-Fehler beim Spiel-Download

**Beobachtung:** Der Launcher meldet wiederholt
`CDN_UNAVAILABLE` beziehungsweise unterbrochene Downloads. Gleichzeitig
erreichen Linux `curl`, DNS und die SWG-CDN-Endpunkte den Server korrekt.

**Ursache:** Die Windows-/Reqwest-HTTPS-Schicht des Launchers baut unter
Proton nicht zuverlässig Verbindungen zum SWG-CDN auf. Dies ist kein
Schreib-, Prefix- oder Speicherplatzproblem. Der Launcher erkennt die Dateien
anschließend als vorhanden, kann sie aber nicht selbst herunterladen.

**Workaround:** `./bin/swg-infinity sync` lädt das aktuelle Manifest und alle
51 benötigten Dateien über Linux `curl` herunter. Jede Datei wird mit der im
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

## Grenzen des Workarounds

Der Sync umgeht nur den defekten Downloadpfad des Launchers. Er ersetzt keine
zukünftige Korrektur in der Launcher-/Reqwest-Implementierung. Bei einer neuen
Manifest-Version muss `sync` erneut ausgeführt werden.

## Updates

Der vorgesehene Update-Prozess ist nicht der interne Downloader des
Launchers, sondern:

```bash
./bin/swg-infinity update
```

Dabei werden Runner, Launcher, feste WebView2-Runtime und Spiel-Dateien
aktualisiert. Der Spiel-Sync lädt das aktuelle Manifest über Linux `curl`,
vergleicht Größe und MD5 jeder Datei und lädt ausschließlich neue oder
geänderte Dateien erneut herunter.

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

Die folgenden Werte wurden mit dem aktuellen Manifest geprüft:

- 51 benötigte Dateien
- 6.860.555.512 Bytes
- 0 fehlende Dateien
- 0 Dateien mit falscher Größe
- MD5 aller Dateien stimmt
