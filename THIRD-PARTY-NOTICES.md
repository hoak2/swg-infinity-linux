# Third-party notices

This repository contains scripts only. It downloads or redistributes the
following third-party components, which keep their own licenses.

## SWG-infinity-proton by Einharr (MIT)

The runner (`SWG-Proton-11.0-13-patched`, Einharr's build `SWG-Proton-1-test1`)
and the trimmed WebView2 package are redistributed as assets of the release
`v1.0.1`. Source: <https://github.com/Einharr/SWG-infinity-proton>

```text
MIT License

Copyright (c) 2026 Einharr

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Proton, Wine, DXVK, vkd3d-proton

The runner archive is a custom Proton build based on
[dwproton](https://github.com/dawn-winery/dwproton-mirror) and carries the
applicable license files of Proton, Wine, DXVK and vkd3d-proton (for example
`LICENSE` and `LICENSE.OFL` in the runner folder).

The build recipe (pinned dwproton base, Wine commit and the ole32 patch) is in
[Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
(`build.sh`, `patches/`); the sources are the upstream projects linked there.
Distributed binaries are provided as-is, without warranty.

## Microsoft Edge WebView2 Fixed Version Runtime

Microsoft software, copyright Microsoft Corporation. The license notice is in
[WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt) (also attached to the release
`v1.0.1`). See the
[WebView2 distribution documentation](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution).

## UMU and Steam Linux Runtime

`setup` downloads the official UMU 1.4.4 release of
[umu-launcher](https://github.com/Open-Wine-Components/umu-launcher) (GPLv3)
after verifying its SHA-256 checksum; this project does not redistribute it.
The zipapp bundles urllib3, six, python-xlib and truststore under their own
licenses. On first use UMU downloads the Steam Linux Runtime from Valve into
`~/.local/share/umu`; it keeps its own licenses.

## SWG Infinity

This project is an unofficial compatibility layer. It does not distribute SWG
Infinity, its launcher or any game files; the launcher and the game files are
downloaded from the official servers.
