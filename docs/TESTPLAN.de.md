# Testplan: SWG Infinity auf Fedora 45 (GNOME und KDE)

Stand: Dezember 2026. Die UMU-Integration ist seit dem 20.12.2026 per
Fast-Forward-Merge in `main` (Commit `8fd835d`); der vorherige Stand von `main`
ist als Branch `archive/main-before-umu` gesichert. Vor dem Merge wurde sie auf
einem echten Fedora-45-Laptop installiert und getestet: UMU-Installation,
Prefix-Initialisierung, `SWG-Proton-11.0-13-patched`, bedienbarer Launcher,
Launcher-Skalierung, TLS-Proxy mit Update-Check und tatsächlicher Spielstart.
Zusätzlich auf dem Host automatisiert geprüft: `tests/run.sh`,
Launcher-Download und -Extraktion sowie die UMU-Installation aus dem offiziellen
Release inklusive SHA-256-Prüfung. Der GNOME/KDE-Vergleich auf den Test-VMs und
eine Uninstall-Testrunde bleiben optional offen.

## Testumgebung

> **Lokale Testkonfiguration:** Die Adressen, der Benutzername und der
> Schlüsseldateiname in dieser Tabelle und in den Standardwerten von
> `scripts/transfer-to-vms.sh` beschreiben ausschließlich die lokalen Test-VMs
> des Maintainers. Sie enthalten keine Zugangsdaten (keine Passwörter oder
> Schlüssel), gehören nicht zur Projektkonfiguration und werden für die Nutzung
> von SWG Infinity nicht benötigt. Für eigene VMs `SWG_VM_GNOME`, `SWG_VM_KDE`,
> `SWG_SSH_USER` und `SWG_SSH_KEY` setzen.

| VM | Zugang | Desktop | Host |
| --- | --- | --- | --- |
| `swg-test-gnome` | `swgtest@192.168.122.63` | Fedora 45 Workstation, GNOME/Wayland | `.63` |
| `swg-test-kde` | `swgtest@192.168.122.118` | Fedora 45 KDE Plasma, Wayland | `.118` |

Beide VMs sind per SSH mit `~/.ssh/swg-test_ed25519` erreichbar. Vor
GUI-Tests muss auf beiden VMs eine grafische Sitzung für `swgtest` angemeldet
sein. Die Tabelle beschreibt die vorbereitete Testumgebung; ein vollständiger
GNOME/KDE-Durchlauf auf den VMs ist nicht dokumentiert.

## Übertragung

```bash
scripts/transfer-to-vms.sh --dry-run   # nur prüfen
scripts/transfer-to-vms.sh             # Git-Bundle übertragen und klonen
```

Das Skript überträgt ausschließlich committete Dateien des aktuellen Branches
als Git-Bundle per SSH/SCP und prüft die SHA-256-Summe auf der VM.
`config/local.env`, Logs, Caches, `.git`-Zugangsdaten und nicht committete
Dateien werden nicht übertragen. Voraussetzung auf dem Host: sauberer
Arbeitsbaum und bekannter SSH-Hostschlüssel in `~/.ssh/known_hosts`.

## Projektanforderungen

| Baustein | Anforderung | Stand auf den VMs |
| --- | --- | --- |
| Wine/Proton | Gepinnter `SWG-Proton-11.0-13-patched` (SHA-256 geprüft), 64-Bit-Prefix, kein systemweites Wine nötig | Noch nicht installiert; `wine` fehlt bewusst, `setup` lädt den Runner herunter |
| Lutris | Fedora-Paket `lutris`; Spielregistrierung in `pga.db` über `register-lutris.py` | Noch nicht installiert |
| Python | `python3`, `python3-pyyaml`, `python3-pillow`; TLS-Helfer nutzen nur Standardbibliothek | Vorhanden (Python 3.15, PyYAML 6.0.3, Pillow 12.3.0) |
| TLS-Proxy | `openssl`, `curl`, `jq`, `7z`, `unzip`, `file`, `sha256sum`; lokale CA nur im Wine-Prefix; Proxy nur auf `127.0.0.1:18080` und nur während des Launchers | `openssl` fehlt auf GNOME, auf KDE vorhanden; übrige Werkzeuge vorhanden |
| 32-Bit-Laufzeit | `glibc.i686`, `gnutls.i686`, `mesa-libGL.i686`, Mesa- und Vulkan-Pakete (`i686`) | Noch nicht installiert; `/lib/ld-linux.so.2` fehlt |
| System | Fedora 45 x86_64, ca. 28–31 GB frei, je 4 GB RAM | Erfüllt |

Die vollständige Paketliste und Reihenfolge stehen in `bin/swg-infinity`
(`install_packages`, `setup`).

## Testfälle pro VM

### 1. Code-Transfer und Integrität (ohne Installation)

- `scripts/transfer-to-vms.sh --dry-run` auf dem Host: SSH und Bundle-Prüfung OK.
- Auf der VM nach Übertragung: `git -C ~/swg-infinity-linux status`,
  `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD` stimmen mit dem Host überein.
- Keine `config/local.env`, keine SSH-/Git-Schlüssel, keine Logs im Zielordner.
- `bash -n bin/swg-infinity install.sh scripts/lib/common.sh tests/run.sh scripts/transfer-to-vms.sh`
- `tests/run.sh` läuft durch (benötigt `python3` mit PyYAML, `bash`, `tar`, `grep`
  sowie coreutils, findutils und diffutils).

### 2. Voraussetzungen und Setup (auf dem Laptop durchgeführt, auf den VMs optional)

- `./bin/swg-infinity check` zeigt vor dem Setup die fehlenden Pakete an.
- `./bin/swg-infinity setup` installiert Pakete/Runner, erstellt Prefix,
  Launcher, WebView2, Spiel-Dateien und Lutris-Eintrag.
- `./bin/swg-infinity doctor` meldet 0 Fehler.
- Lutris-Eintrag `swg-infinity` ist in `lutris --list-games --json` vorhanden.
- Runner, WebView2 und Prefix liegen unter den erwarteten Pfaden in
  `~/.local/share` bzw. `~/Games/swg-infinity`.

### 3. Start, Launcher und Anzeige

- `./bin/swg-infinity start` startet Proxy und Launcher über Lutris.
- Launcher zeigt kein weißes Fenster; WebView2-Runtime wird gefunden.
- Manifest- und Spiel-Downloads funktionieren, kein `CDN_UNAVAILABLE`.
- Schließen des Launcher-Fensters beendet ihn ohne Absturz
  (ole32-Patch `RevokeDragDrop`).
- GNOME: Start unter Wayland, Update-Dialog mit `zenity` (falls Update
  verfügbar), HiDPI-/Skalierungstest mit `./bin/swg-infinity scale 1.5`
  und Zurücksetzen mit `scale reset`.
- KDE: Start unter Wayland/KWin, Fenster- und Fokusverhalten, gleiche
  Proxy-/Download-Prüfung; Abweichungen zu GNOME dokumentieren.

### 4. TLS-Proxy und Sicherheit

- Während des Launchers lauscht Port 18080 nur auf `127.0.0.1`
  (`ss -ltnp 'sport = :18080'`), nach Ende des Launchers nicht mehr.
- `curl --proxy http://127.0.0.1:18080 --cacert <ca.crt>` liefert das Manifest;
  ein nicht freigegebener Host wird abgelehnt.
- CA-Zertifikat und privater Schlüssel liegen nur unter
  `~/.local/state/swg-infinity-linux/tls` bzw. im Wine-Prefix, nicht in der
  Linux-System-CA-Ablage.
- Keine Tokens, Passwörter oder Zugangsdaten in Repo, VM-Home, Shell-Historien
  oder Logs.

### 5. Update, Sync und Aufräumen

- `./bin/swg-infinity sync` prüft Spiel-Dateien per MD5 und lädt nur Fehlendes.
- `./bin/swg-infinity update` aktualisiert Runner, Launcher, WebView2 und
  Lutris-Eintrag idempotent.
- `./bin/swg-infinity uninstall --yes` entfernt die Installation sauber,
  ohne Repo, `config/local.env` und Fedora-Pakete zu löschen (nur in einer
  separaten Testrunde, nicht vor Abschluss der GNOME/KDE-Vergleichstests).

## Ergebnisprotokoll

Pro VM festhalten: Distribution/Desktop, Datum, Commit, Ergebnis der Schritte
1–5, relevante Logausschnitte aus Lutris/Launcher sowie Abweichungen zwischen
GNOME und KDE. Fehler gezielt mit `lutris -d`, `journalctl --user` und den
Launcher-Logs eingrenzen; keine Snapshots zurücksetzen.
