# AGENTS

Professor Devin teaches the Devin CLI with command rounds, pop quizzes,
simulated problem sets, and labs. All modes share points and
card review dates.

## Layout and commands

- `dojo/dojo.py`: one file, Python 3.8+, standard library only. The first
  functions show output, check data, pick cards, and grade commands.
  `Dojo` runs a session. The functions below it show reports and run CLI commands.
- `dojo/content/*.json`: the cards. `dojo/content/help/` holds saved
  `--help` text used to grade command cards. Neither command rounds nor
  problem sets execute what the player types; only labs do.
- Tests: `cd dojo && python3 -m unittest discover -s tests -v`
- Lint: `cd dojo && flake8 --max-line-length 120 dojo.py tests/`
- Install: `install.sh` (links into `~/.local/bin`) or `get.sh` (curl installer).
  Commands: `menu`, `train`, `play`, `stats`, `categories`, `list`, `reset`, `setup`, `help`.
- Screenshots: `python3 tools/screenshots.py` → `assets/*.png` (regenerate
  after UI changes; needs `rsvg-convert` or `magick`). Pass
  `--text-dir dojo/transcripts` to refresh the matching text captures.
- Website: `web/build.sh` → `_site/` runs `dojo.py` in the browser (Pyodide +
  xterm.js). `.github/workflows/pages.yml` tests and deploys it to GitHub Pages on
  every push to `main`. Preview: `cd _site && python3 -m http.server`.
- Mascot art and SVG instructions: [dojo/DESIGN.md](dojo/DESIGN.md#mascot).

## Constraints

- `chrome()` makes labels, headings, and status text lowercase. Keep
  `Professor Devin` and `Devin CLI` capitalized. Do not change the case of
  questions, answers, card text, or command output.
- Use plain, exact words. A small otter joke is fine;
  keep jokes out of command examples, error details, and source quotations.
- No foreground colors besides the accent (ember `38;5;208`, only on the `❭`
  marker); a test rejects `\x1b[3x` literals. See `dojo/DESIGN.md`.
- Shell cards in `dojo/content/commands.json` quote `GUIDE.md` lines verbatim
  and cite them by line number: keep those lines intact when editing the guide
  and run `python3 tools/relink_guide_sources.py` afterwards (a test checks it).
- Command practice uses Devin CLI 3000.16.16 (`dojo/content/help/VERSION`).
  Include the main commands, not every CLI flag.
- Keep the game rules in `dojo/SPEC.md` and screen rules in `dojo/DESIGN.md`
  in sync with `dojo.py`.
- Use comments for rules the code must follow and easy-to-miss details.
  Document steps and game rules here or in the spec, not in code comments.
