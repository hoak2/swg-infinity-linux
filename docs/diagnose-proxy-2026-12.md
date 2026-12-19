# Diagnoseprotokoll: Launcher und Proxy, Dezember 2026

Dieses Protokoll hält den Stand für eine spätere Sitzung fest. Es beschreibt
einen konkreten Test, keine allgemein bestätigte Lösung. Bei einem neuen
Problem zuerst den aktuellen Repository-, Prefix- und Prozesszustand prüfen;
Pfade, Softwarestände und Daten auf dem Rechner können sich geändert haben.

## Ziel und Rahmen

- SWG Infinity soll auf Fedora über Lutris starten und seine Spiel-Dateien
  **im Launcher über den lokalen TLS-Proxy** herunterladen. Ein manueller
  Konsolen-Sync ist keine gewünschte Endlösung.
- Möglichst beim ursprünglichen Setup bleiben und jeweils nur eine Änderung
  testen. Einen funktionierenden Prefix, Cache oder andere Daten nicht ohne
  ausdrückliche Zustimmung löschen oder überschreiben.
- Der Agent hatte keinen direkten Zugriff auf die betroffenen Rechner;
  Beobachtungen und Befehlsausgaben stammen vom Nutzer.

## Repository- und Rechnerstand zum Testzeitpunkt

- Ausgangspunkt war `main` bei `382dfe2`. Der Schnellinstallationsbefehl
  installiert `main`, nicht automatisch den unten genannten Testbranch.
- `fedora-kde-plasma` (zuvor `copilot/test-proxy-download-lock`) baut darauf
  auf: `006aed8` testet eine Dateisperre und einen separaten Proxy-Cache;
  `bfdf548` ergänzt die automatische Anlage der Cache-Unterordner. Spätere
  Änderungen ergänzen FreeType und ein systemweites Fedora-Update im Setup.
- Der erfolgreiche vollständige Launcher-Download verwendete den Code von
  `006aed8`, **nachdem die Cache-Unterordner manuell angelegt wurden**. Die
  automatische Ordneranlage aus `bfdf548` ist mit einem frischen
  Launcher-Download noch nicht durchgehend geprüft.
- Der lokale Worktree `~/swg-proxy-lock-test` wurde für diesen Test mit
  `--detach` auf `FETCH_HEAD` angelegt. Er aktualisiert sich nicht automatisch,
  wenn der entfernte Branch neue Commits erhält. Vor Änderungen dort
  `git status --short --branch` und `git log -1 --oneline` prüfen.
- Ein älterer experimenteller Branch `copilot/test-ge-proton-unpatched`
  enthielt einen anderen Streaming-Ansatz (`750333a`) und wurde gelöscht. Ein
  funktionierender vollständiger Launcher-Download damit wurde nicht nachgewiesen; unklar
  blieb insbesondere, ob bei dem Versuch tatsächlich der geänderte Proxy
  lief. Nicht als bestätigten Fix behandeln.
- PR #3 (`copilot/fedora-multilib-dependencies`) enthält Fedora-Abhängigkeits-
  und experimentelle WebView2-/DLL-Änderungen. Er war zum Zeitpunkt dieses
  Protokolls offen. Die WebView2-Änderung und der Override sind nicht als
  Lösung nachgewiesen.
- Der betroffene Rechner nutzte Fedora 45, KDE/Wayland und Intel UHD 630; ein
  anderer funktionierender Rechner GNOME/Wayland und Intel Iris Xe. Mesa
  26.3.2 funktionierte auf dem anderen Rechner; ein Mesa-Downgrade wurde
  nicht begründet. Launcher-EXE,
  `msedge.dll` und `msedgewebview2.exe` hatten auf beiden Rechnern dieselben
  Prüfsummen; das schließt andere Unterschiede nicht aus.

## Start- und Prefix-Versuche

1. Zu Beginn meldete Lutris fehlende i686-Bibliotheken für OpenGL, Vulkan und
   GnuTLS; Wine meldete außerdem fehlendes FreeType. Bei der Nachinstallation
   kollidierten unterschiedliche Fedora-i686- und x86_64-Paketversionen.
   Nach einer Fedora-Aktualisierung und Bibliotheksinstallation verschwand
   dieser Konflikt. Das ursprüngliche Setup hatte keine explizite
   FreeType-i686-Abhängigkeit; im Testbranch wurde sie inzwischen ergänzt.
   Der Testbranch führt jetzt außerdem vor der Paketinstallation ein
   systemweites `dnf -y upgrade --refresh` aus. Ein vollständiges frisches
   Setup mit diesem automatischen Ablauf ist offen.
2. Der Launcher meldete zunächst einen WebView2-Fehler `0x800700AA`. Lutris war
   auf dem neuen Rechner zuvor noch nie gestartet worden; beim ersten Öffnen
   lud es weitere Komponenten herunter. UMU-Runtimes `steamrt3` und `steamrt4`
   wurden initialisiert. Danach änderte sich das Fehlerbild, aber ein
   nutzbares Fenster im ursprünglichen Prefix war damit nicht belegt.
3. Ein separater, mit UMU initialisierter Prefix zeigte mit ungepatchtem
   GE-Proton 11-19 die Launcher-Oberfläche. GE-Proton 10-34 zeigte in einem
   bestehenden Prefix ein transparentes Fenster. Die temporären GE-Proton-11-
   Runner wurden später entfernt. Diese Versuche veränderten mehrere
   Bedingungen und identifizieren deshalb keine alleinige Ursache.
4. Eine Kopie des funktionierenden GE-11-Test-Prefixes wurde mit
   `SWG-Proton-11.0-13-patched` gestartet. Proton migrierte die Prefix-Kopie
   beim Runner-Wechsel; der Launcher öffnete sich. Dieser Vergleichs-Prefix
   war beim Test `~/Games/swg-runner-vergleich.LxaKFE`; sein ursprünglicher
   GE-Test-Prefix war `~/Games/swg-ge-test.9T3J14`. Ein frischer, direkt mit
   dem gepatchten Runner und UMU initialisierter Prefix wurde nicht als
   isolierter Kontrollversuch bestätigt.

Der gepatchte Runner ist **dwproton 11.0-13**, nicht GE-Proton, mit einem
Wine-ole32-Patch gegen einen `RevokeDragDrop`-Absturz beim Schließen. Die
Patchquelle und der Build stammen aus `Einharr/SWG-infinity-proton`; dieses
Repository verteilt den gebauten Runner als Release. Die Community-Anleitung
nennt dagegen GE-Proton 10-34, Fsync aus, Mouse Warp Override aus und den
WebView2-Evergreen-Bootstrapper. Das Projekt verwendet eine feste Runtime;
ein Wechsel auf Evergreen wurde hier nicht als Lösung nachgewiesen.

## Proxy: Beobachtungen und Versuche

Der Launcher erreichte den lokalen Proxy: wiederholte
`GET /files/live/infinity_custom_01.tre`-Anfragen erschienen im Log. Der
Windows-Proxy war im Test-Prefix auf `127.0.0.1:18080` gesetzt. Der Proxy
erzeugt über eine lokale CA Zertifikate; seine direkten Upstream-Aufrufe
entfernen Proxy- und CA-Umgebungsvariablen und verwenden System-CAs.

Auf `main` lädt der Proxy eine Spiel-Datei zuerst vollständig per Linux
`curl --continue-at -` in eine `.part`-Datei im Spielverzeichnis, prüft deren
MD5 und antwortet erst danach dem Launcher. `ThreadingTCPServer` verarbeitet
Anfragen parallel; auf `main` gibt es keine Dateisperre. Launcher und Proxy
verwenden denselben Zielpfad.

Die Datei `infinity_custom_01.tre` im Vergleichs-Prefix war zunächst
1.516.702.689 Bytes groß; das Manifest erwartete 929.601.867 Bytes. Ein
`curl: (33)` meldete, ein Download könne wegen fehlender Byte-Range-
Unterstützung nicht fortgesetzt werden. Ein späterer direkter Test für
`Range: bytes=0-0` lieferte nach Redirect HTTP 206 mit
`Content-Range: bytes 0-0/929601867`. Das bestätigt nur diesen Test, nicht
jeden möglichen Fortsetzungs-Offset oder ein früheres Serververhalten.

Um einen Schreibkonflikt zwischen Launcher und Proxy zu isolieren, wurde der
Proxy testweise auf einen separaten Cache umgeleitet, zunächst **ohne**
Dateisperre. Dort liefen drei `curl`-Prozesse gleichzeitig für dieselbe
`.part`-Datei; die Ziel-Datei im Testcache erreichte 1.316.526.411 Bytes,
eine `.part`-Datei 580.186.112 Bytes, während die Datei im Spiel-Prefix
nicht vorhanden war. Ein reiner Konflikt zwischen Launcher und Proxy erklärt
diesen Befund nicht. Gleichzeitig in dieselbe `.part`-Datei schreibende
Prozesse sind eine plausible Ursache, aber nicht abschließend bewiesen.

Beim Beenden des Proxys liefen drei `curl`-Kindprozesse weiter. Sie wurden
einzeln anhand von PID, Prozessname und exaktem Ausgabepfad geprüft und
beendet. Keine pauschalen Prozess-Kill-Befehle verwenden.

Der Testbranch kombinierte anschließend den separaten Cache **mit** einer
Sperre je Datei. `infinity_custom_01.tre` wurde im Cache mit 929.601.867 Bytes
gespeichert; ihre MD5 `7906e8837a96323e581814cb65b321b7` stimmte zu diesem
Zeitpunkt mit dem Manifest überein. Im Prefix lag sie ebenfalls mit der
erwarteten Größe; dort wurde die MD5 in diesem Test nicht separat geprüft.

Zunächst scheiterten spätere Dateien mit `curl: (23)`: Unterordner wie
`miles` und `string/en` fehlten im neuen Proxy-Cache. Der Launcher legt
Verzeichnisse im eigenen Prefix an, nicht in diesem Cache. Die benötigten
Cache-Ordner wurden für den Versuch aus dem Manifest angelegt. Danach meldete
der Nutzer: **Download abgeschlossen und Spiel gestartet**. Dies belegt die
Kombination aus Sperre, separatem Cache und manuell angelegten Ordnern für
diesen Test; es belegt nicht, dass der separate Cache dauerhaft nötig ist.
Cache-Trennung allein hatte zuvor nicht genügt; die Sperre ohne Cache-Trennung
wurde noch nicht isoliert getestet.

Die vom Test erzeugte Cache-Kopie benötigt zusätzlichen Plattenplatz. Der
betreffende Test verwendete einen temporären Cache unter
`~/.cache/swg-lock-cache.5aHpq1/swg-infinity-linux/proxy-game-lock-test`;
ohne `SWG_XDG_CACHE_HOME` liegt der Testbranch-Cache standardmäßig unter
`~/.cache/swg-infinity-linux/proxy-game-lock-test`. Diese Daten nicht
ungefragt entfernen.

## Hinweise für die Fortsetzung

- `start` registriert bzw. schreibt die Lutris-Konfiguration neu. Ein
  manueller Lutris-Einstellungsversuch kann daher beim nächsten Start
  überschrieben werden.
- `config/local.env` wird vor `config/default.env` eingelesen und kann
  übergebene Umgebungswerte überschreiben. Ein separater Worktree hat seine
  eigene lokale Konfiguration; vor Tests die tatsächlich verwendeten Werte
  und den Prefix prüfen.
- Nur einen Proxy auf Port 18080 verwenden. Vor einem Folgetest Launcher und
  bisherigen Startbefehl schließen; nach einem Abbruch gezielt auf zugehörige
  `curl`-Prozesse prüfen. Keine pauschale Prozessbeendigung.
- Umgebungs- und UMU-Debuglogs können sensible Daten enthalten. Nur relevante,
  bereinigte Zeilen teilen; Zertifikatschlüssel niemals teilen.
- Die aktuelle automatische Ordneranlage mit einem frischen, isolierten
  Cache im Launcher testen. Danach bei Bedarf **nur die Cache-Trennung**
  gegenüber dem erfolgreichen Aufbau ändern, um zu prüfen, ob die
  Dateisperre alleine genügt. Keine funktionierende Installation dafür
  überschreiben.
- Vor einer dauerhaften Übernahme auch Abbruch und weiterlaufende
  Kindprozesse, erneute Starts, beschädigte `.part`-Dateien, Range-Fehler,
  lange Downloads und frische Fedora-Einrichtung prüfen. Der derzeitige
  Testbranch ist keine bestätigte Lösung für alle diese Fälle.
- Die lokalen Projekttests und der hinzugefügte Sperren-Test liefen auf dem
  Entwicklungsrechner; ein vollständiger Test auf einem frisch eingerichteten
  Rechner und die automatische Ordneranlage im Launcher stehen aus.
