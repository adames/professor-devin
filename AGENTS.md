# AGENTS

Professor Devin teaches the Devin CLI with command rounds, pop quizzes, exams,
and labs. `dojo/dojo.py` is Python 3.8+ and standard-library only.

## Add content

- Commands: `dojo/content/commands.json`; flashcards: `cards*.json`; exams:
  `scenarios*.json`; labs: `drills.json`.
- Use course IDs `start`, `sessions`, `modes`, `models`, or `account`. Command
  `category` and `topic` must match.
- Commands need `id`, `category`, `topic`, `tier`, `task`, `answers`, `hint`,
  `explain`, and `kind`; fixes also need `broken` and `error`.
- Flashcards need `id`, `topic`, `q`, `answers`, `keywords`, `hint`, and
  `explain`. Exams and labs follow the validators in `dojo.py`.
- Use saved help or the retained CLI docs as sources. Command answers must
  match the saved text. Explain what each command does in plain language;
  keep `source_file` and line citations current.
- Tests cover schemas, course coverage, answer matching, and lesson behavior.

## Code and checks

- `content/help/` is the captured Devin CLI 3000.16.16 help. Keep it when the
  game depends on it.
- Command rounds and exams never execute typed input; labs run commands only
  in their isolated arena.
- `chrome()` lowercases game labels. Preserve `Professor Devin`, `Devin CLI`,
  and all learner content and command output.
- Use basic ANSI colors only: yellow for the `❭` prompt and hint labels, cyan
  for commands, green for success, and red for failure. Keep labels, glyphs,
  and separators readable with color disabled.
- Keep `SPEC.md` and `DESIGN.md` aligned with `dojo.py`.
- Test: `cd dojo && python3 -m unittest discover -s tests`
- Lint: `cd dojo && flake8 --max-line-length 120 dojo.py tests/ ../tools/`
- Screenshots: `python3 tools/screenshots.py --text-dir dojo/transcripts`;
  only the home screen is kept as a PNG.
- Website: `bash web/build.sh`.
