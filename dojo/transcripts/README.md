# Saved terminal output

The current 90-column examples are `prof-home.txt`, `prof-orientation.txt`,
`prof-train.txt`, `prof-ticket.txt`, `prof-stats.txt`, and
`prof-categories.txt`. Refresh them and the README images from the repo root with:

    python3 tools/screenshots.py --text-dir dojo/transcripts

The other 72-column examples are older. Don't use them to check current
wording or layout.

## What the files show

- `drill-d-<name>-right.txt` / `drill-d-<name>-wrong.txt` — live drill
  captures: the same drill passing and failing.
- `combo-s<N>-*.txt` — archived mystery-ticket runs, described under
  "Archived scenario notes" in `../SPEC.md`. `combo-sup-win-bash.txt` is the support-pack ticket for the
  Windows `bash.exe` case (R-WIN-BASH in `../content/support/SOURCES.md`).
- `prof-*.txt` / `prof-*.ansi` — Professor mode review captures:
  `prof-train.txt` (seeded training excerpt), `prof-forms.txt` (recognize /
  fill-in / recall / fix forms), `prof-categories.txt` (course table),
  `prof-deck.txt` (command cards in review format), `prof-color.ansi` (raw
  color capture).
- `render/prof-light.html`, `render/prof-dark.html` — HTML renders of
  `prof-color.ansi` in light and dark themes.
- `devin-user-state-before.txt`, `devin-user-state-after.txt`,
  `devin-user-state-diff.txt`, `devin-config-diff.txt` — before/after state of
  `~/.config` and `~/.local/share` recorded around a drill, showing what the
  CLI writes locally.
- `session.txt` — a captured game session.
- `unittest.txt`, `flake8.txt` — test-suite and lint output captures.
- `color-*.ansi` — raw terminal color demos (`color-demo.ansi`,
  `color-stats.ansi`).
