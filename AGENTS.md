# AGENTS

Professor Devin teaches the Devin CLI through command rounds, flashcards,
simulated mystery tickets, and live drills. All four share XP and review
scheduling.

## Layout and commands

- `dojo/dojo.py`: one file, Python 3.8+, standard library only. The top-level
  helpers cover rendering, validation, scheduling, and command grading.
  `Dojo` runs a session; the functions below it render reports and dispatch CLI
  commands.
- `dojo/content/*.json`: the decks. `dojo/content/help/` holds captured
  `--help` text used to grade command cards. Neither command rounds nor
  tickets execute what the player types; only live drills do.
- Tests: `cd dojo && python3 -m unittest discover -s tests -v`
- Lint: `cd dojo && flake8 --max-line-length 120 dojo.py tests/`
- Install: `install.sh` (symlink into ~/.local/bin) or `get.sh` (one-line
  curl installer). CLI surface includes `menu`, `train`, `play`, `stats`,
  `categories`, `list`, `reset`, `setup` (profile wizard), `help`.
- Screenshots: `python3 tools/screenshots.py` → `assets/*.png` (regenerate
  after UI changes; needs `rsvg-convert` or `magick`). Pass
  `--text-dir dojo/transcripts` to refresh the matching text captures.

## Constraints

- `chrome()` lowercases chrome (labels/headers/status), except for the proper
  names `Professor Devin` and `Devin CLI`; content (questions,
  answers, card text, command output) is never re-cased.
- The Professor speaks plainly and precisely. A small otter pun is welcome;
  keep jokes out of command examples, error details, and source quotations.
- No foreground colors besides the accent (ember `38;5;208`, only on the `❭`
  marker); a test rejects `\x1b[3x` literals. See `dojo/DESIGN.md`.
- Shell cards in `dojo/content/commands.json` quote `GUIDE.md` lines verbatim
  and cite them by line number: keep those lines intact when editing the guide
  and run `python3 tools/relink_guide_sources.py` afterwards (a test checks it).
- Command practice is pinned to Devin CLI 3000.16.16 (`dojo/content/help/VERSION`);
  the command deck is a curated core, not exhaustive CLI coverage.
- Behaviour details: `dojo/SPEC.md` (mechanics) and `dojo/DESIGN.md` (styling)
  are the sources of truth — keep them in sync with `dojo.py`.
- Keep comments for invariants and gotchas. Document workflows and mechanics
  here or in the spec rather than narrating the code.
