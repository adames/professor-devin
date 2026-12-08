# Professor Devin player guide

## Install

Use macOS or Linux with Git and Python 3.8 or newer. No Python packages are
needed. On macOS, run `xcode-select --install` if the command-line tools
are missing.

Run the [quick installer](../README.md#install-and-start), or install from a clone:

    git clone https://github.com/adames/professor-devin.git
    cd professor-devin
    bash install.sh

`install.sh` links `professor-devin` into `~/.local/bin` and offers to add
that folder to your PATH. Run `professor-devin` to start, or skip the install
and run `./professor-devin` from the project folder.

## Profiles

You start on the beginner profile: command cards start as multiple choice,
and your first rounds show one-line `tip` hints. Run `professor-devin setup`
or open orientation (menu 0) to pick another:

- **new to it** (default) — the beginner profile.
- **already using it** — the veteran profile: every write card asks for the
  full command from the start, and no tips are shown.

Profiles change the questions and tips, not points, levels, or review dates.
Commands like `train`, `play`, and `stats` never ask about setup.

## The home menu

In a terminal, `professor-devin` opens the home menu; `professor-devin menu`
opens it anywhere. A lesson started from the menu shows the command you can
use next time.

| Key | Activity | Same thing from the CLI |
| - | - | - |
| 0 | Orientation: how a round works, and your level | `professor-devin setup` |
| 1 (or just ↵) | Today's class: 10 command rounds, then an exam | `professor-devin train` |
| 2 | Courses: practice one course in a suggested order | `professor-devin train <course-id>` |
| 3 | Study hall: pick a pop quiz, exam, or lab | `professor-devin play --mode flash\|combo\|drill` |
| 4 | Report card: course grades, cards due, what to study next | `professor-devin stats` and `categories` show more detail |
| q | Quit | — |

Courses accepts a number, course ID, or displayed title. Press Enter to go
back. A course is done when all its command cards reach box 4 or 5. The first
unfinished course is marked next. The report card uses the share of correct
command answers in each course; it shows not started before any attempts.
The ordered IDs and titles are `start`, `sessions`, `modes` (modes & plans),
`models` (models & context), and `account` (repo & account).
Today's class remains 10 command rounds and one exam. A single-course lesson,
such as `professor-devin train sessions`, runs that course's command rounds,
up to two of its due or unseen pop quizzes, then one of its exams if assigned.
It never picks an exam from another course.

In study hall, **pop quiz** asks short flashcard questions, **exam**
asks you to inspect evidence and decide what to do in a simulated shell, and **lab** runs
real Devin CLI commands on this machine.

## What you see in a round

![A training round](../assets/train.png)

- `round 3/10 · sessions · recall` counts the rounds, names the course and the
  form; the right side shows your level, curriculum progress, XP, and streak
  multiplier.
- `✱` marks the task to do.
- The dim line above the prompt lists keys such as `?`, `skip`, and `quit`.
- Type at the bare `❭ ` prompt. An empty
  submission in a command round or flashcard doesn't count as an attempt.
- `● well reasoned +15 xp` is a correct command answer. A miss shows `not quite`, then
  `answer`/`command`, the `devin --help` lines the answer came from, the
  explanation. Command-card answers are always judged and a miss stays wrong.
- Only flashcards with long free-text answers ask whether to count a miss as
  correct. Type `y` if your answer means the same thing; that halves the XP.
- `?` shows the hint once (it halves that round's XP), `skip` reveals the
  answer and moves on, `quit` stops and saves. Ctrl-C saves too.

## Four kinds of command questions

- **recognize** — you see a command and pick what it does (1-4, or a-d, or
  type the task text).
- **fill in** — a command with one piece blanked out; type the missing part,
  or the whole command.
- **recall** — write the whole command from the task.
- **fix** — a broken command and its real error; type the corrected command.

## Exams

![An exam](../assets/ticket.png)

Work through everyday tasks: resuming a review, sharing repo instructions,
and sharing a checklist as a skill. The simulated shell never runs your commands. Each set
shows how many turns you have. Type commands
at the `❭ dev@… $` prompt; an empty command doesn't spend a turn. New
evidence commands fill the evidence dots (`●○○○`) and build the combo
multiplier (up to x3). `problem` shows the brief again, `hint` suggests a command
and costs 10 XP, `solve` moves to the questions, and `quit` ends the
session. When the turns run out, choose what the evidence shows, then type
the command you'd use as the next step. Your best exam score is saved to beat
on replay.

## Labs (live drills)

Only live drills need the [Devin CLI](https://docs.devin.ai/cli/introducing-devin-cli).
Drills run real `devin` commands on your machine inside
`$PROFESSOR_HOME/arena/<drill-id>/`. A drill is skipped when your platform or
a required program is missing, when `devin auth status` reports
`Not logged in`, when it may use credits without `--allow-credits`, or under
`--no-live`. If no drill is available, the game tells you why and tries a
flashcard. Inside a drill, `!<command>` runs a shell command in the arena as
often as you like; `give up` shows the explanation and `quit` ends the session.

## Card review

Every item lives in one of five boxes:

| Box after a correct answer | Wait before it is due |
|---:|---:|
| 2 | 1 day |
| 3 | 3 days |
| 4 | 7 days |
| 5 | 21 days |

A miss resets the card to box 1, due now. Command-card boxes choose the form:
box 1 recognize, box 2 fill in, box 3+ recall.

## XP

- Command rounds: recognize 5, fill in 10, recall or fix 15. A hint halves
  the round.
- Pop quizzes: 10, or 5 with a hint or a self-grade on a long free-text answer.
- Live drills: 25 plus a speed bonus of up to 15.
- Exams: 50 + 10 per evidence command + 5 per unused turn, times the best
  combo; a wrong evidence answer costs 20, a correct next step adds 25.

The streak multiplier is `1 + 0.25 × streak`, capped at x3. Your level tracks
the share of command cards, flashcards, and exams answered correctly at least
once; labs do not count. Its bands begin at 0% Pebble pup, 20% Shallows intern,
40% River developer, 60% Boulder engineer, 80% Bedrock architect, and 95%
Deep-sea CTO. XP does not set your level. Crossing a band prints a notice after
the round, and `stats` shows progress toward the next band.

Course accuracy includes command cards, pop quizzes, exams, and labs. The
overall grade averages the accuracy of started courses equally, from A+ at 97%
through D- at 60%; below 60% is F. No started courses means no overall grade.

## Command reference

    professor-devin [menu]                          home menu
    professor-devin train [COURSE ...] [--rounds N] [--tier 1|2|3] [--seed N]
    professor-devin play [--mode flash|drill|combo] [--topic REGEX]
                         [--rounds N] [--seed N] [--no-live] [--allow-credits]
    professor-devin stats
    professor-devin categories
    professor-devin list [--type flash|drill|combo|command]
    professor-devin reset [--yes]
    professor-devin setup                          beginner or veteran profile
    professor-devin help [COMMAND]
    professor-devin -h | --help    -V | --version

`--rounds` defaults to 10, `--tier` to 3, `--seed` repeats a shuffle.
`--no-live` skips drills; `--allow-credits` permits credit-using ones.
`reset` asks for confirmation unless `--yes`.

For Bash flashcards, run `./drill.sh [N] [regex]` from the project folder.
The questions are in [cards.tsv](../cards.tsv).

## Saved progress

The game saves progress in `state.json`. It uses the folder in
`PROFESSOR_HOME` first, then `DOJO_HOME`, then `~/.professor-devin/`.
Live drills use the `arena/` folder there. To erase your profile and
progress, run `professor-devin reset`.

## Troubleshooting

- `professor-devin: command not found` — easiest: re-run the installer,
  `curl -fsSL https://raw.githubusercontent.com/adames/professor-devin/main/get.sh | bash`,
  or add `export PATH="$HOME/.local/bin:$PATH"` to your shell rc, or run
  `./professor-devin` from the repo.
- No colors — colors need a terminal with `NO_COLOR` unset; force them in a
  pipe with `FORCE_COLOR=1`.
- Glyphs look wrong — the game needs a UTF-8 terminal; it falls back to
  ASCII automatically when the encoding isn't UTF-8.
- Layout wider or narrower than expected — the game follows the terminal
  width up to 120 columns; set `COLUMNS=<n>` to override it.
- `installed cli version unavailable` in the banner — the game still works; only live
  drills need the CLI.

## Development

- Tests: `cd dojo && python3 -m unittest discover -s tests -v`
  (`flake8 --max-line-length 120 dojo.py tests/` if you have flake8).
- After a screen change, run `python3 tools/screenshots.py --text-dir dojo/transcripts`
  from the project folder. This refreshes the screenshots and transcripts. It
  needs `rsvg-convert` or ImageMagick's `magick`.
- Shell cards quote `../GUIDE.md` lines verbatim and cite them by line
  number. After editing the guide, run `python3 tools/relink_guide_sources.py`
  to re-point the citations (a test checks they match).
