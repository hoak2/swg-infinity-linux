**English** | [Deutsch](TROUBLESHOOTING.de.md)

# Troubleshooting

## White launcher window

**Cause:** The Evergreen WebView2 installation from Winetricks does not work
reliably with the launcher and can produce a white window.

**Solution:** This project uses a pinned WebView2 runtime. The path is passed
to the launcher via `WEBVIEW2_BROWSER_EXECUTABLE_FOLDER`.

A prefix created by plain `wineboot`/`wine cmd /c exit` can also keep the
launcher white. New prefixes are therefore initialized through UMU/Proton
(`umu-run`). If the UMU runtime is missing, setup stops with an error instead
of falling back to plain Wine. Complete existing prefixes are left untouched.
An incomplete prefix (one of the `*.reg` files is missing) is retried through
UMU with a warning and without deleting data. For a fresh prefix, set a
different `SWG_PREFIX` (e.g. in `config/local.env`) and run setup again. The
game files stay in the old prefix, so `setup` downloads the complete game
again into the new prefix unless you copy `drive_c/SWG Infinity` from the old
prefix first; files that are already there are verified by MD5 instead of
downloaded.

The patched runner `SWG-Proton-11.0-13-patched` is a separate fix: it contains
a Wine ole32 patch (no reference held on the registered drop target) that
prevents a crash in `RevokeDragDrop` when the launcher window is closed.

## UMU installation fails

`setup` installs UMU automatically from the official release and verifies its
SHA-256 checksum. If that fails, check the internet connection and remove a
corrupt cached archive in `~/.cache/swg-infinity-linux/`, then run setup again.
A manual installation is described in the README. The RPMs from the UMU
release do not install on Fedora 45 (they target an older Python ABI).

## Wine prefix creation fails with a container runtime error

**Observation:** `setup` stops while creating the Wine prefix and the log
contains `Failed to match ... with a container runtime`.

**Cause:** An outdated system-wide UMU launcher is used instead of the pinned
version this project is tested with (UMU 1.4.4).

**Solution:** Use the pinned UMU: set `SWG_UMU_RUN` to
`${HOME}/.local/share/lutris/runtime/umu/umu-run` in `config/local.env` and
run `setup` again. The setup installs the pinned UMU there when no UMU is
found; an already working system UMU is kept, which can be the outdated one.

## Launcher does not start: Lutris reports missing DXVK, VKD3D, NVAPI or D3D Extras

**Observation:** Lutris aborts with `No path can be generated for DXVK
because no version information is available` (or VKD3D, DXVK-NVAPI or
D3D Extras).

**Cause:** A fresh Lutris installation has none of its runtime components
yet; Lutris downloads them on its first graphical start.

**Solution:** Start Lutris once in a graphical session and let it download
the components, or install them without a GUI:

```bash
python3 scripts/lutris-runtime.py
```

Then start SWG Infinity again.

## Launcher reports CDN errors when downloading the game

**Observation:** The launcher repeatedly reports `CDN_UNAVAILABLE` or
interrupted downloads. At the same time, Linux `curl`, DNS and the SWG CDN
endpoints reach the server correctly.

**Cause:** Under Proton, the launcher's Windows/reqwest HTTPS layer does not
reliably establish direct connections to the SWG CDN. This is not a write,
prefix or disk space problem.

**Fix:** `./bin/swg-infinity start` creates a local certificate authority,
trusts it in the Wine prefix and starts a local HTTPS proxy. The launcher uses
this proxy through the Windows system proxy settings. The proxy stops
automatically together with the launcher.

**Fallback:** `./bin/swg-infinity sync` downloads the current manifest and all
required files with Linux `curl`. Every file is verified against the MD5 sum
given in the manifest. Files that are already valid are skipped; incomplete
files are resumed.

The command is also run automatically by `setup` and `update`:

```bash
./bin/swg-infinity sync
./bin/swg-infinity doctor
```

The files are located at:

```text
~/Games/swg-infinity/drive_c/SWG Infinity/Live
```

## Limits of the TLS fix

The local proxy fixes the direct Windows/reqwest connection to the SWG CDN. It
does not replace a future fix in the launcher/reqwest implementation. The
native sync remains available for repairs and automated installations.

## Network Test: Game Login Server reports Request timed out

**Observation:** In the launcher under **Support → Network Test**, `API
Server` is green, but `Game Login Server` is red with `Request timed out.` and
about 5000 ms.

**Cause:** The launcher's network test only runs the Windows command
`ping -n 1 -w 5000 <gameHost>` (ICMP) and does not connect to the game port.
The game login hosts (`game.swginfinity.com` and `tc.swginfinity.com`, both
`148.113.160.16` at the time of investigation) do not answer ICMP echoes. A
Linux `ping` on the same machine also ends with `100% packet loss`, while the
API and service status are reachable. The timeout is therefore a false alarm
from the upstream launcher, not a Linux, Wine, Proton or local proxy problem.

**Solution:** Ignore the Game Login Server line as long as `API Server` is
green and the game service status is operational, and start the game normally.
If the game itself cannot reach the login server, there is a real network
block. Fixing the test itself requires an upstream launcher change that probes
the game port or protocol instead of ICMP.

## Updates

The intended update process is:

```bash
./bin/swg-infinity update
```

This updates runner, UMU, launcher, pinned WebView2 runtime and game files.
The game
sync fetches the current manifest via Linux `curl`, compares the MD5 of every
file with the manifest and only re-downloads new or changed files. The launcher
itself can download updates through the local TLS proxy.

If the launcher starts a game update in its UI and reports a CDN/network error,
its internal state must not be taken as proof of installation. Instead:

1. Close the launcher.
2. Run `./bin/swg-infinity sync`.
3. Run `./bin/swg-infinity doctor`.
4. Open the launcher again via `./bin/swg-infinity start`.

For a complete update including launcher and runtime, `./bin/swg-infinity
update` is the right command.

## Verification

`./bin/swg-infinity doctor` uses the current manifest to check that no file is
missing and that the MD5 of all files matches.

## Launcher too small / scaling

Ctrl + mouse wheel zooms the launcher only for the running session. The
WebView2 option `--force-device-scale-factor` has no effect because the
launcher sets the WebView2 arguments itself. The same applies to
`WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` (for example `--disable-gpu`): the
pinned WebView2 runtime does not pass it on to `msedgewebview2.exe` (verified
2026-12). The Wine DPI value helps permanently:

```bash
./bin/swg-infinity scale 1.8
./bin/swg-infinity scale reset
```

The value (`LogPixels` in the Wine prefix) applies to launcher and game
together and also enlarges the windows. A separation is not implemented. On a
Surface Pro 9 (13" display, 2880×1920, desktop scaling 2x), where the scaling
was introduced and tested, 1.8 to 2.0 were tested as well readable; at 2.0 the
window was very large. If the launcher is still running when you change the
value, it only takes effect after the next start.

## Mouse pointer offset in the launcher

If the mouse pointer is offset from the position the launcher reacts to, check
the desktop scaling first (GNOME: Settings → Displays → Scale). The launcher
scaling is described above. The Lutris game profile already sets
`MouseWarpOverride: disable`, so no manual change is needed there.

If the launcher shows the wrong mouse pointer – invisible, or stuck as a
vertical double arrow – that is Wine bug
[#58922](https://bugs.winehq.org/show_bug.cgi?id=58922): the launcher UI runs in
`msedgewebview2.exe`, and WebView2 sets the cursor from a different process
than the one owning the window. Wine cannot apply that pointer and keeps
showing the last one set – often the window frame's resize cursor.

Workarounds:

- Open another Wine program in the same prefix (e.g. `notepad`), click into it
  once and keep it open until the launcher window appears. It can be closed
  afterwards.
- Do not use a Wine virtual desktop – the resize cursor sticks there in
  particular.
- Long term only a patched Wine/Proton runner helps, falling back to the
  standard arrow (patch in the Wine bug). Hand, text and resize pointers then
  stay the normal arrow, because Wine cannot read the other process's cursor.

## Game too small or too large (zoom in game)

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

The launcher has its own settings for this under **Settings → Quality of Life →
Display & Scaling**:

- **Fullscreen downscale (4K monitor / TV):** The game renders at half the
  resolution and is scaled up to the screen. The interface therefore appears
  about twice as large; mouse coordinates are converted automatically.
  Recommended for 4K displays, works with DXVK. Turning it off restores the
  previous state.
- **Fullscreen downscale factor:** Divisor for the resolution. 2.0 halves it
  exactly (sharpest result), 1.5 enlarges less, 2.5 or 3.0 more.

Changes are saved immediately and apply at the next game start. Together with
`./bin/swg-infinity scale` (see above) the size can be adjusted.

## Xalia `TaskCanceledException` warnings in the log

**Observation:** The log contains repeated warnings like:

```text
WARNING: Exception ignored:
System.Threading.Tasks.TaskCanceledException: A task was canceled.
  at Xalia.Win32.CommandThread.OnBackgroundThread[T] ...
  at Xalia.Win32.AccessibleProvider.FetchLocation (System.Boolean polling) ...
```

**Cause:** Xalia is Wine's accessibility bridge (MSAA/UIA to AT-SPI). It polls
the screen location of UI elements on a background thread. When a window or
element is closed while polling, the task is cancelled and Wine discards the
exception by design ("Exception ignored").

**Solution:** None needed. The warnings are harmless and do not affect the
launcher, downloads or the game. They come from Wine, not from this project.
