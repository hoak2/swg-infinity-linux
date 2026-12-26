[English](TESTPLAN.md) | **Deutsch**

# Testplan: SWG Infinity Launcher unter Linux (Fedora, Ubuntu, Arch und openSUSE)

Stand: Dezember 2026, v2.4.2. Erfolgreich getestet: Fedora 45 Workstation
(GNOME) und Fedora 45 KDE Plasma auf echter Hardware sowie Ubuntu 26.04 LTS
(GNOME), Arch Linux (KDE Plasma) und openSUSE Tumbleweed (GNOME) in VMs.
Installation, Launcher-Anmeldung, Downloads und Spielstart funktionieren auf
allen vier Distribution-Familien.
Bazzite (KDE Plasma) wurde in einer VM bis zur Launcher-UI getestet. Das weiße
Launcher-Fenster ist behoben; die Ursache war ein Wine-Prefix, der nicht über
UMU/Proton erstellt wurde.

## Testumgebung

Die Tests nutzen die folgenden VM-Profile. Adressen, SSH-Benutzernamen und
Schlüsselpfade sind maschinenspezifisch und stehen nicht im Repository; jede
testende Person verwendet ihre eigenen Werte.

| VM | Desktop | Host |
| --- | --- | --- |
| `swg-test-gnome` | Fedora 45 Workstation, GNOME/Wayland | VM |
| `swg-test-kde` | Fedora 45 KDE Plasma, Wayland | VM |
| `swg-test-ubuntu` | Ubuntu 26.04 LTS, GNOME/Wayland | lokal (QEMU) |
| `swg-test-arch` | Arch Linux, KDE Plasma/Wayland | lokal (QEMU) |
| `swg-test-suse` | openSUSE Tumbleweed, GNOME/Wayland | lokal (QEMU) |

Für `scripts/transfer-to-vms.sh`
[`config/local-test.env.example`](../config/local-test.env.example) nach
`config/local-test.env` kopieren (nicht eingecheckt) und die eigenen VMs
eintragen, oder `SWG_VM_GNOME`, `SWG_VM_KDE`, `SWG_SSH_USER` und `SWG_SSH_KEY`
setzen. Die Datei enthält keine Passwörter oder Schlüssel. Die VMs sind per
SSH mit dem Schlüssel aus `SWG_SSH_KEY` erreichbar; vor GUI-Tests muss eine
entsperrte grafische Sitzung für den SSH-Benutzer laufen.

Wichtige Hinweise:

- GUI-Tests in der Ubuntu-VM brauchen **mindestens 8 GB RAM** für die VM.
  Mit 4 GB beendet `systemd-oomd` unter Last Prozesse und der Launcher
  bleibt ein weißes Fenster.
- Wird ein GUI-Programm per SSH gestartet, muss die Sitzungsumgebung
  mitgegeben werden, insbesondere `DISPLAY`, `WAYLAND_DISPLAY` und
  `XAUTHORITY` (das `-auth`-Argument von Xwayland, siehe
  `pgrep -af Xwayland`). Ohne `XAUTHORITY` startet Wine, öffnet aber kein
  Fenster („Authorization required" im Log).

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

Das Skript verbindet auf Port 22. Läuft eine VM auf einem anderen SSH-Port
(zum Beispiel eine lokal gestartete QEMU-VM), das Bundle manuell übertragen:

```bash
git bundle create /tmp/swg.bundle HEAD
scp -P <port> /tmp/swg.bundle <user>@<vm-host>:~/
ssh -p <port> <user>@<vm-host> \
  "cd ~/swg-infinity-linux && git fetch ~/swg.bundle 'refs/heads/*:refs/remotes/transfer/*' && git checkout -B <branch> refs/remotes/transfer/<branch>"
```

## Projektanforderungen

| Baustein | Anforderung |
| --- | --- |
| Wine/Proton | Gepinnter `SWG-Proton-11.0-13-patched` (SHA-256 geprüft), 64-Bit-Prefix, kein systemweites Wine nötig |
| Lutris | Paket `lutris`; Spielregistrierung in `pga.db` über `register-lutris.py` |
| Python | `python3`, PyYAML, Pillow (`python3-pillow` auf Fedora, `python3-pil` auf Debian/Ubuntu, `python-pillow` auf Arch); die TLS-Helfer nutzen nur die Standardbibliothek |
| TLS-Proxy | `openssl`, `curl`, `jq`, `7z`, `unzip`, `file`, `sha256sum`; lokale CA nur im Wine-Prefix; Proxy nur auf `127.0.0.1:18080` und nur während des Launchers |
| 32-Bit-Laufzeit | Fedora: `glibc.i686`, `gnutls.i686`, `mesa-libGL.i686`, Mesa-/Vulkan-Pakete (`i686`). Debian/Ubuntu: i386-Multiarch (`dpkg --add-architecture i386`) mit `libc6:i386`, `libgnutls30t64:i386`, `libgl1:i386`, `libglx-mesa0:i386`, `mesa-vulkan-drivers:i386`, `libvulkan1:i386`. Arch: Multilib mit `lib32-glibc`, `lib32-gnutls`, `lib32-mesa`, `lib32-vulkan-icd-loader` |
| System | Fedora 45, Ubuntu 26.04, Arch Linux oder openSUSE Tumbleweed, x86_64, ca. 28–31 GB frei (VM-Disk für beide Branches ≥ 80 GB), mindestens 4 GB RAM (8 GB für GUI-Tests in der VM) |

Die vollständige Paketliste und Reihenfolge stehen in `bin/swg-infinity`
(`install_packages_fedora`, `install_packages_debian`, `setup`).

## Testfälle pro VM

### 1. Code-Transfer und Integrität (ohne Installation)

- `scripts/transfer-to-vms.sh --dry-run` auf dem Host: SSH und Bundle-Prüfung OK.
- Auf der VM nach Übertragung: `git -C ~/swg-infinity-linux status`,
  `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD` stimmen mit dem Host überein.
- Keine `config/local.env`, keine SSH-/Git-Schlüssel, keine Logs im Zielordner.
- `bash -n bin/swg-infinity install.sh scripts/lib/common.sh tests/run.sh scripts/transfer-to-vms.sh`
- `tests/run.sh` läuft durch (benötigt `python3` mit PyYAML, `bash`, `tar`, `grep`
  sowie coreutils, findutils und diffutils).
- `python3 tests/check_docs.py` läuft durch und `./bin/swg-infinity version`
  zeigt die Version aus `CHANGELOG.md`.

### 2. Voraussetzungen und Setup

- `./bin/swg-infinity check` zeigt vor dem Setup die fehlenden Pakete an.
- `./bin/swg-infinity setup` installiert Pakete/Runner, erstellt Prefix,
  Launcher, WebView2, Spiel-Dateien und Lutris-Eintrag.
- Fedora: `dnf`, RPM-Paketnamen mit `i686`-Suffixen.
  Debian/Ubuntu: `apt-get`, i386-Multiarch wird bei Bedarf aktiviert.
  Arch: `pacman`, Multilib wird bei Bedarf aktiviert.
  SUSE: `zypper`, die 32-Bit-Bibliotheken sind in den Hauptrepositories.
- `./bin/swg-infinity doctor` meldet 0 Fehler.
- Lutris-Eintrag `swg-infinity` ist in `lutris --list-games --json` vorhanden
  (benötigt eine Grafiksitzung; sonst meldet `doctor` fälschlich „nicht registriert").
- Runner, WebView2 und Prefix liegen unter den erwarteten Pfaden in
  `~/.local/share` bzw. `~/Games/swg-infinity`.

### 3. Start, Launcher und Anzeige

- `./bin/swg-infinity start` startet Proxy und Launcher über Lutris.
- Launcher zeigt kein weißes Fenster; WebView2-Runtime wird gefunden und die
  Anmelde-Oberfläche ist bedienbar.
- Manifest- und Spiel-Downloads funktionieren, kein `CDN_UNAVAILABLE`.
- Pause und Fortsetzen eines großen Downloads: Der Download setzt an der
  bereits übertragenen Position fort (`Range`-Antwort `206`) statt neu zu starten.
- Umschalten auf den Test-Center-Branch: `manifest-tc.json` und
  `/files/tc/` werden geladen, ohne Live-Dateien zu überschreiben.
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
  ohne Repo, `config/local.env` und Systempakete zu löschen. Die
  Uninstall-Testrunde läuft auf der Ubuntu-VM (Wegwerf-Testobjekt); auf den
  Fedora-VMs erst nach Abschluss der GNOME/KDE-Vergleichstests.

## Ergebnisprotokoll

Pro VM festhalten: Distribution/Desktop, Datum, Commit, Ergebnis der Schritte
1–5, relevante Logausschnitte aus Lutris/Launcher sowie Abweichungen zwischen
GNOME und KDE. Fehler gezielt mit `lutris -d`, `journalctl --user` und den
Launcher-Logs eingrenzen; keine Snapshots zurücksetzen.

Die ausführlichen Phasen-Ergebnisse (Phase 3–11: VM-Erstellung, UMU-Prefix,
Launcher-Fix, Proxy, Reviews) pflegt der Maintainer außerhalb des
Repositories; im Repository steht nur dieser Testplan.
