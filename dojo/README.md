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

## First run and profiles

The first time the menu opens you are asked how well you know the Devin CLI:

- **new to it** (default) — the beginner profile: command cards start as
  multiple choice, and your first rounds show one-line `tip` hints.
- **already using it** — the veteran profile: every write card asks for the
  full command from the start, and no tips are shown.

Profiles change the questions and tips, not points, levels, or review dates.
Change your profile with `professor-devin setup`. Commands like `train`,
`play`, and `stats` skip setup. If you already chose the beginner profile,
you still get tips when you start a lesson with `professor-devin train`.

## The home menu

In a terminal, `professor-devin` opens the home menu; `professor-devin menu`
opens it anywhere. A lesson started from the menu shows the command you can
use next time.

| Key | Activity | Same thing from the CLI |
| - | - | - |
| 0 | Orientation: how practice works | — |
| 1 (or just ↵) | Today's class: 10 command rounds, then a problem set | `professor-devin train` |
| 2 | Courses: practice one topic in a suggested order | `professor-devin train <topic>` |
| 3 | Study hall: pick a pop quiz, problem set, or lab | `professor-devin play --mode flash\|combo\|drill` |
| 4 | Report card: course grades, cards due, what to study next | `professor-devin stats` and `categories` show more detail |
| q | Quit | — |

Courses accepts a number or a topic name. Press Enter to go back. A course
is done when all its command cards reach box 4 or 5. The first unfinished
course is marked next. The report card uses the share of correct command
answers in each course; it shows not started before any attempts.

In study hall, **pop quiz** asks short flashcard questions, **problem set**
asks you to inspect evidence and decide what to do in a simulated shell, and **lab** runs
real Devin CLI commands on this machine.

## What you see in a round

![A training round](../assets/train.png)

- `round 3/11 · launch · recall` counts the rounds, names the topic and the
  form; the right side shows your level, XP, and streak multiplier.
- `✱` marks the task to do.
- The dim line above the prompt lists keys such as `?`, `skip`, and `quit`.
- The prompt is labeled `❭ command:`, `❭ choice:`, or `❭ answer:`. An empty
  submission in a command round or flashcard doesn't count as an attempt.
- `● well reasoned +15 xp` is a correct command answer. A miss shows `not quite`, then
  `answer`/`command`, the `devin --help` lines the answer came from, the
  explanation. If your answer was valid, type `y` at
  `❭ Professor Devin: Does your answer mean the same thing? y/n`.
- `?` shows the hint once (it halves that round's XP), `skip` reveals the
  answer and moves on, `quit` stops and saves. Ctrl-C saves too.

## Four kinds of command questions

- **recognize** — you see a command and pick what it does (1-4, or a-d, or
  type the task text).
- **fill in** — a command with one piece blanked out; type the missing part,
  or the whole command.
- **recall** — write the whole command from the task.
- **fix** — a broken command and its real error; type the corrected command.

## Problem sets

![A problem set](../assets/ticket.png)

Work through developer tasks such as resuming a review, sharing repo
instructions, connecting an issue tracker, or understanding an approval
prompt. There are 12 core problem sets and an extra on Node and shell
environments. The simulated shell never runs your commands. Each set
shows how many turns you have. Type commands
at the `❭ dev@… $` prompt; an empty command doesn't spend a turn. New
evidence commands fill the evidence dots (`●○○○`) and build the combo
multiplier (up to x3). `problem` shows the brief again, `hint` suggests a command
and costs 10 XP, `solve` moves to the questions, and `quit` ends the
session. When the turns run out, answer what the evidence shows and
what you would do next from the numbered choices.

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

- Command rounds: recognize 5, fill in 10, recall or fix 15. A hint or a
  self-grade halves the round.
- Pop quizzes: 10, or 5 with a hint or self-grade.
- Live drills: 25 plus a speed bonus of up to 15.
- Problem sets: 50 + 10 per evidence command + 5 per unused turn, times the best
  combo; a wrong evidence answer costs 20, a correct next step adds 25.

The streak multiplier is `1 + 0.25 × streak`, capped at x3. Your level is
`floor(sqrt(xp / 50)) + 1`: freshman (1–2), sophomore (3–4), junior (5–6),
senior (7–8), graduate (9), and professor (10+). Crossing a level prints a
notice after the round; `stats` shows XP needed for the next level.

## Command reference

    professor-devin [menu]                          home menu
    professor-devin train [CATEGORY ...] [--rounds N] [--tier 1|2|3] [--seed N]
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
