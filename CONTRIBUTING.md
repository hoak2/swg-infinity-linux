# Contributing

Thanks for helping improve SWG Infinity on Linux. Bug reports, fixes,
documentation improvements and tests are welcome.

## Reporting problems

- Open an issue at
  <https://github.com/hoak2/swg-infinity-linux/issues> for bugs and questions.
  The issue templates ask for the details needed to reproduce a problem.
- Include the output of `./bin/swg-infinity version` and
  `./bin/swg-infinity doctor`, your distribution and desktop, and the relevant
  log lines.
- Do **not** open a public issue for a suspected security vulnerability. Report
  it privately as described in [SECURITY.md](SECURITY.md).

## Development setup

The tool is a Bash script (`bin/swg-infinity`, helpers in
`scripts/lib/common.sh`) with small Python helpers in `scripts/` and tests in
`tests/`. Requirements on the host:

- `bash`, `git`, coreutils, findutils, diffutils
- `python3` with PyYAML (`python3-yaml`), plus Pillow for some helpers
- `shellcheck` (warnings fail in CI)

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
bash tests/run.sh
python3 tests/proxy_loopback.py
python3 tests/check_docs.py
```

`tests/run.sh` covers syntax, unit tests and isolation checks. CI additionally
runs ShellCheck with `-S warning` and a Python syntax check.

## Branches and commits

- Develop on a `feature/<name>` branch created from `develop`.
- Merge into `develop`; `main` is only fast-forwarded to a release tag.
- Do not commit directly to `main`.
- Never commit credentials, tokens, keys or `config/local.env`.
- Use short commit messages in the style `type(scope): description`, for
  example `fix(proxy): reject unknown hosts` or `docs: document hide-clutter`.

## Conventions

- Keep the shell robust: quote variables, use `set -Eeuo pipefail`, avoid
  hardcoded home paths and clean up temporary files.
- Keep English and German documentation in sync (`README.md`/`README.de.md`,
  `SECURITY.md`/`SECURITY.de.md`, `TROUBLESHOOTING.md`/`TROUBLESHOOTING.de.md`,
  `docs/TESTPLAN.md`/`docs/TESTPLAN.de.md`).
- Document user-visible commands in the usage table of both READMEs;
  `tests/check_docs.py` enforces this.
- Add a changelog entry under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md),
  using the Keep a Changelog categories (`Added`, `Changed`, `Fixed`,
  `Removed`).
- Do not add binary assets that are not used by the documentation or the tool.
- Do not commit machine-specific test VM addresses, user names or key paths.
  Use `config/local-test.env` (ignored, template
  `config/local-test.env.example`) or environment variables.

## Release checklist (maintainers)

1. Rename `## Unreleased` in `CHANGELOG.md` to `## vX.Y.Z - YYYY-MM-DD`.
2. Run `bash tests/run.sh`, `python3 tests/proxy_loopback.py` and
   `python3 tests/check_docs.py`.
3. Commit on `develop`, tag the commit with `vX.Y.Z` and push both.
4. Create the GitHub release from the changelog section. Start the release
   notes with a consistent header so the release page is self-explanatory:

   ````markdown
   Install or upgrade on Linux:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
   ```

   Runner and WebView2 assets are attached to release `v1.0.1`;
   `config/default.env` pins their SHA-256 checksums.
   ````

5. Fast-forward `main` to the release tag so the quick-install URL serves the
   current version.
6. Optional: update the repository's social preview card under **Settings →
   Social preview** with [`docs/social-preview.png`](docs/social-preview.png)
   (1280×640) so shared links show the launcher screenshot.
